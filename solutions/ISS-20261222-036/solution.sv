// 設計：Type-II Charge-Pump PLL 行為模型（含 CP 上/下電流失配、VCO 增益偏移、環路濾波器極零點）
// 檢查：lock_time_cycles / output_period_jitter_ps / cp_current_mismatch_pct / vco_kvco_error_ppm
module pll #(
    parameter real F_REF      = 100.0e6,   // 參考頻率 100 MHz
    parameter real F_OUT      = 3.2e9,     // 輸出頻率 3.2 GHz
    parameter int   DIV       = 32,        // 分頻比
    parameter real CP_I       = 50.0e-6,   // CP 電流 50 uA
    parameter real CP_MISMATCH= 0.01,      // CP source/sink 失配 1%
    parameter real KVCO       = 200.0e6,   // VCO 增益 200 MHz/V
    parameter real KVCO_ERR   = 0.0002,    // VCO 增益偏移 200 ppm
    parameter real C1         = 10.0e-12,  // 環路濾波器電容 10 pF
    parameter real R1         = 1.0e3,     // 環路濾波器電阻 1 kΩ
    parameter real VDD        = 0.9,       // 電源電壓
    parameter real VCO_KVCO_NOISE = 0.001  // VCO 增益隨機擾動比例
)(
    input  wire ref_clk,
    input  wire rst_n,
    output wire out_clk,
    output wire lock,
    output real vctrl,
    output real cp_up_i,
    output real cp_dn_i,
    output real kvco_actual
);

    // 相位累加器（參考與回授）
    real ref_phase = 0;
    real fb_phase  = 0;
    real out_phase = 0;
    real out_freq  = F_REF * DIV;

    // CP 與濾波器狀態
    real vctrl_reg = VDD/2;
    real vctrl_int = VDD/2;
    real cp_up_val = CP_I * (1 + CP_MISMATCH/2);
    real cp_dn_val = CP_I * (1 - CP_MISMATCH/2);
    real kvco_actual_reg = KVCO * (1 + KVCO_ERR);

    // 鎖定偵測
    integer lock_cnt = 0;
    reg     lock_reg = 0;

    // 週期抖動量測
    real last_edge_time = 0;
    real period_sum = 0;
    real period_sq_sum = 0;
    integer period_cnt = 0;
    real period_rms = 0;
    real period_pp  = 0;
    real period_min = 1e9;
    real period_max = 0;

    // 參考週期計數（鎖定時間）
    integer ref_cycles = 0;

    // 輸出時脈產生（簡易：相位累加器邊緣）
    assign out_clk = (out_phase >= 0.5) ? 1'b1 : 1'b0;
    assign lock    = lock_reg;
    assign vctrl   = vctrl_reg;
    assign cp_up_i = cp_up_val;
    assign cp_dn_i = cp_dn_val;
    assign kvco_actual = kvco_actual_reg;

    // 參考時脈上緣：CP 充電（up）
    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            ref_phase <= 0;
            ref_cycles <= 0;
        end else begin
            ref_phase <= ref_phase + 1.0;
            ref_cycles <= ref_cycles + 1;
            // CP up pulse：電荷注入濾波器
            vctrl_int <= vctrl_int + (cp_up_val * 0.1e-9) / C1; // 假設脈衝寬度 0.1 ns
        end
    end

    // 回授時脈上緣：CP 放電（down）
    always @(posedge out_clk or negedge rst_n) begin
        if (!rst_n) begin
            fb_phase <= 0;
        end else begin
            fb_phase <= fb_phase + 1.0;
            vctrl_int <= vctrl_int - (cp_dn_val * 0.1e-9) / C1;
        end
    end

    // 環路濾波器：RC 低通 + 整流器（近似）
    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            vctrl_reg <= VDD/2;
        end else begin
            real v_target = vctrl_int;
            // 一階低通：vctrl_reg += (v_target - vctrl_reg) * dt / (R1*C1)
            real dt = 1.0 / F_REF;
            real tau = R1 * C1;
            vctrl_reg <= vctrl_reg + (v_target - vctrl_reg) * dt / tau;
            // 限制在電源範圍內
            if (vctrl_reg < 0) vctrl_reg <= 0;
            if (vctrl_reg > VDD) vctrl_reg <= VDD;
        end
    end

    // VCO：頻率隨控制電壓變化
    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            out_phase <= 0;
            out_freq <= F_REF * DIV;
        end else begin
            real kvco_use = kvco_actual_reg * (1 + VCO_KVCO_NOISE * ($urandom(seed) / 2147483647.0 - 0.5));
            out_freq = F_REF * DIV + kvco_use * (vctrl_reg - VDD/2);
            // 相位累加：out_phase += out_freq * dt / F_REF (週期歸一化)
            real dt = 1.0 / F_REF;
            out_phase <= out_phase + out_freq * dt / F_REF;
            if (out_phase >= 1.0) out_phase <= out_phase - 1.0;
            if (out_phase < 0)    out_phase <= out_phase + 1.0;
        end
    end

    // 鎖定偵測與抖動統計
    always @(posedge out_clk or negedge rst_n) begin
        if (!rst_n) begin
            lock_cnt <= 0;
            lock_reg <= 0;
            last_edge_time <= 0;
            period_sum <= 0;
            period_sq_sum <= 0;
            period_cnt <= 0;
            period_rms <= 0;
            period_pp <= 0;
            period_min <= 1e9;
            period_max <= 0;
        end else begin
            real now = $time;
            real T = 1.0 / F_OUT;
            real freq_err_ppm = 0;

            // 週期量測
            if (last_edge_time > 0) begin
                real period_ps = (now - last_edge_time) * 1e-12; // ns -> ps
                period_sum <= period_sum + period_ps;
                period_sq_sum <= period_sq_sum + period_ps * period_ps;
                period_cnt <= period_cnt + 1;
                if (period_ps < period_min) period_min <= period_ps;
                if (period_ps > period_max) period_max <= period_ps;
                period_rms <= sqrt(period_sq_sum / period_cnt - (period_sum/period_cnt)**2);
                period_pp <= period_max - period_min;
            end
            last_edge_time <= now;

            // 頻率誤差偵測（100 ppm 門檻）
            freq_err_ppm = abs(out_freq - F_OUT) / F_OUT * 1e6;
            if (freq_err_ppm < 100) begin
                lock_cnt <= lock_cnt + 1;
                if (lock_cnt > 10) lock_reg <= 1; // 連續 10 個週期視為鎖定
            end else begin
                lock_cnt <= 0;
                lock_reg <= 0;
            end
        end
    end

    // 鎖定時間：從啟動到 lock_reg 為 1 的參考週期數
    integer lock_time_cycles;
    always @(posedge lock_reg) begin
        lock_time_cycles = ref_cycles;
    end

endmodule

// 自檢 Testbench
module tb;
    parameter SEED = 1;
    integer seed;

    reg  ref_clk = 0;
    reg  rst_n = 0;
    wire out_clk;
    wire lock;
    wire [31:0] dummy;
    real vctrl, cp_up_i, cp_dn_i, kvco_actual;

    // 實例化 PLL
    pll u_pll (
        .ref_clk(ref_clk),
        .rst_n(rst_n),
        .out_clk(out_clk),
        .lock(lock),
        .vctrl(vctrl),
        .cp_up_i(cp_up_i),
        .cp_dn_i(cp_dn_i),
        .kvco_actual(kvco_actual)
    );

    // 參考時脈 100 MHz（10 ns 週期）
    always #5 ref_clk = ~ref_clk;

    // 量測變數
    integer ref_cycles = 0;
    real period_sum = 0, period_sq_sum = 0;
    integer period_cnt = 0;
    real last_edge = 0;
    real period_rms = 0, period_pp = 0;
    real period_min = 1e9, period_max = 0;
    integer lock_time_cycles = 0;
    reg  locked = 0;

    // CP 失配與 VCO 增益誤差計算
    real cp_mismatch_pct;
    real kvco_error_ppm;

    // 啟動
    initial begin
        seed = SEED;
        rst_n = 0;
        #20 rst_n = 1;
    end

    // 參考週期計數
    always @(posedge ref_clk) begin
        if (rst_n) ref_cycles <= ref_cycles + 1;
    end

    // 輸出邊緣：抖動與鎖定偵測
    always @(posedge out_clk) begin
        if (rst_n && last_edge > 0) begin
            real Tps = ($time - last_edge) * 1e-3; // 時單位為 ns，轉 ps
            period_sum <= period_sum + Tps;
            period_sq_sum <= period_sq_sum + Tps*Tps;
            period_cnt <= period_cnt + 1;
            if (Tps < period_min) period_min <= Tps;
            if (Tps > period_max) period_max <= Tps;
            period_rms <= sqrt(period_sq_sum/period_cnt - (period_sum/period_cnt)**2);
            period_pp <= period_max - period_min;
        end
        last_edge <= $time;

        // 鎖定判斷：頻率誤差 < 100 ppm（這裡以週期誤差代理）
        real T_nom = 1000.0 / 3.2; // 3.2 GHz -> 312.5 ps
        real err_ppm = abs(($time - last_edge)*1e-3 - T_nom) / T_nom * 1e6;
        if (err_ppm < 100) begin
            if (!locked) begin
                lock_time_cycles <= ref_cycles;
                locked <= 1;
            end
        end
    end

    // 結束與輸出
    initial begin
        #2000000; // 模擬 2 ms（足夠鎖定與統計）
        cp_mismatch_pct = abs(u_pll.cp_up_val - u_pll.cp_dn_val) / 50.0e-6 * 100;
        kvco_error_ppm = abs(u_pll.kvco_actual_reg - 200.0e6) / 200.0e6 * 1e6;

        $display("RESULT lock_time_cycles = %f", lock_time_cycles);
        $display("RESULT output_period_jitter_ps = %f", period_rms);
        $display("RESULT cp_current_mismatch_pct = %f", cp_mismatch_pct);
        $display("RESULT vco_kvco_error_ppm = %f", kvco_error_ppm);
        $finish;
    end
endmodule
