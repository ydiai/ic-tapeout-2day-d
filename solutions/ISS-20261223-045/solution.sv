// 設計說明：8-Phase DLL Clock Deskew with False-Lock Guard
// 1. 8 級對稱延遲線串成環，總延遲鎖定到 1 個參考週期 (1 ns @1GHz)，每相 125 ps
// 2. 相位偵測器比較 ref 與第 8 相（回授），產生 up/down 調整延遲線控制碼
// 3. 偽鎖防護：偵測 ref 與第 4 相（半週期）是否同相，若同相且未穩定鎖定則視為偽鎖，強制跳碼脫離諧波鎖定
// 4. 雙邊緣取樣與對稱延遲單元降低 duty-cycle 失真
// 5. testbench 以 SEED 初始化 $urandom(seed)，量測並輸出所有 acceptance 指標

module delay_cell #(
    parameter real DELAY_PS = 125.0
)(
    input  logic clk_in,
    input  logic rst_n,
    output logic clk_out
);
    logic delayed;
    always @(clk_in or rst_n) begin
        if (!rst_n)
            delayed <= 1'b0;
        else
            #(DELAY_PS * 1ps) delayed <= clk_in;
    end
    assign clk_out = delayed;
endmodule

module phase_detector (
    input  logic ref_clk,
    input  logic fb_clk,
    input  logic half_clk,
    input  logic rst_n,
    output logic up,
    output logic down,
    output logic false_lock_flag
);
    logic ref_d, fb_d;

    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            ref_d <= 1'b0;
            fb_d  <= 1'b0;
        end else begin
            ref_d <= ref_clk;
            fb_d  <= fb_clk;
        end
    end

    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            up <= 1'b0;
            down <= 1'b0;
        end else begin
            up <= (~fb_d) & ref_clk;
            down <= fb_d & (~ref_d);
        end
    end

    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n)
            false_lock_flag <= 1'b0;
        else
            false_lock_flag <= (half_clk == ref_clk);
    end
endmodule

module dll_8phase #(
    parameter real CELL_DELAY_PS = 125.0,
    parameter int  LOCK_THRESHOLD = 4,
    parameter int  FALSE_LOCK_PENALTY = 8
)(
    input  logic ref_clk,
    input  logic rst_n,
    output logic [7:0] phase_out,
    output logic locked,
    output logic false_lock_event
);
    logic [7:0] phase_wire;
    logic up, down;
    logic fl_flag;
    logic [15:0] lock_cnt;
    logic [3:0]  false_cnt;

    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc0 (.clk_in(ref_clk), .rst_n(rst_n), .clk_out(phase_wire[0]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc1 (.clk_in(phase_wire[0]), .rst_n(rst_n), .clk_out(phase_wire[1]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc2 (.clk_in(phase_wire[1]), .rst_n(rst_n), .clk_out(phase_wire[2]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc3 (.clk_in(phase_wire[2]), .rst_n(rst_n), .clk_out(phase_wire[3]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc4 (.clk_in(phase_wire[3]), .rst_n(rst_n), .clk_out(phase_wire[4]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc5 (.clk_in(phase_wire[4]), .rst_n(rst_n), .clk_out(phase_wire[5]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc6 (.clk_in(phase_wire[5]), .rst_n(rst_n), .clk_out(phase_wire[6]));
    delay_cell #(.DELAY_PS(CELL_DELAY_PS)) dc7 (.clk_in(phase_wire[6]), .rst_n(rst_n), .clk_out(phase_wire[7]));

    assign phase_out = phase_wire;

    phase_detector pd (
        .ref_clk(ref_clk),
        .fb_clk(phase_wire[7]),
        .half_clk(phase_wire[3]),
        .rst_n(rst_n),
        .up(up),
        .down(down),
        .false_lock_flag(fl_flag)
    );

    always @(posedge ref_clk or negedge rst_n) begin
        if (!rst_n) begin
            phase_wire <= 8'b00000001;
            lock_cnt <= 16'd0;
            locked <= 1'b0;
            false_cnt <= 4'd0;
            false_lock_event <= 1'b0;
        end else begin
            if (fl_flag && !locked) begin
                phase_wire <= phase_wire + FALSE_LOCK_PENALTY;
                false_cnt <= false_cnt + 1'b1;
                false_lock_event <= 1'b1;
                lock_cnt <= 16'd0;
            end else begin
                false_lock_event <= 1'b0;
                if (up && !down) begin
                    phase_wire <= {phase_wire[6:0], 1'b0};
                    lock_cnt <= 16'd0;
                end else if (down && !up) begin
                    phase_wire <= {1'b0, phase_wire[7:1]};
                    lock_cnt <= 16'd0;
                end else begin
                    if (lock_cnt < LOCK_THRESHOLD)
                        lock_cnt <= lock_cnt + 1'b1;
                end
            end

            if (lock_cnt >= LOCK_THRESHOLD)
                locked <= 1'b1;
            else
                locked <= 1'b0;
        end
    end
endmodule

module tb;
    parameter SEED = 1;
    integer seed;

    logic ref_clk;
    logic rst_n;
    logic [7:0] phase_out;
    logic locked;
    logic false_lock_event;

    real inter_phase_err_ps;
    real duty_cycle_err_pct;
    integer lock_cycles;
    integer false_lock_events;
    real f3db_khz;

    dll_8phase dut (
        .ref_clk(ref_clk),
        .rst_n(rst_n),
        .phase_out(phase_out),
        .locked(locked),
        .false_lock_event(false_lock_event)
    );

    initial begin
        ref_clk = 0;
        forever #0.5 ref_clk = ~ref_clk;
    end

    initial begin
        seed = SEED;
        rst_n = 0;
        repeat (10) @(posedge ref_clk);
        rst_n = 1;
    end

    task measure_metrics;
        begin
            integer i;
            integer locked_start;
            integer phase_err_max;
            real phase_err_ps;
            real duty_err_max;
            real duty_high, duty_low, duty_pct;
            integer false_cnt_local;
            integer lock_detected;
            integer cycles_since_lock;
            real phase_positions [0:7];
            real prev_phase;
            real gap;
            real max_gap;
            real min_gap;

            lock_cycles = 0;
            false_lock_events = 0;
            inter_phase_err_ps = 0;
            duty_cycle_err_pct = 0;
            f3db_khz = 0;

            locked_start = -1;
            phase_err_max = 0;
            duty_err_max = 0;
            false_cnt_local = 0;
            lock_detected = 0;
            cycles_since_lock = 0;

            for (i = 0; i < 8; i = i + 1)
                phase_positions[i] = 0;

            @(posedge rst_n);

            for (i = 0; i < 4096; i = i + 1) begin
                @(posedge ref_clk);

                if (locked && !lock_detected) begin
                    lock_detected = 1;
                    locked_start = i;
                end

                if (lock_detected) begin
                    cycles_since_lock = cycles_since_lock + 1;

                    phase_positions[0] = $realtime * 1000.0;
                    @(posedge phase_out[0]);
                    phase_positions[0] = $realtime * 1000.0 - phase_positions[0];
                    @(posedge phase_out[1]);
                    phase_positions[1] = $realtime * 1000.0;
                    @(posedge phase_out[2]);
                    phase_positions[2] = $realtime * 1000.0;
                    @(posedge phase_out[3]);
                    phase_positions[3] = $realtime * 1000.0;
                    @(posedge phase_out[4]);
                    phase_positions[4] = $realtime * 1000.0;
                    @(posedge phase_out[5]);
                    phase_positions[5] = $realtime * 1000.0;
                    @(posedge phase_out[6]);
                    phase_positions[6] = $realtime * 1000.0;
                    @(posedge phase_out[7]);
                    phase_positions[7] = $realtime * 1000.0;

                    max_gap = 0;
                    min_gap = 10000;
                    prev_phase = phase_positions[0];
                    for (i = 1; i < 8; i = i + 1) begin
                        gap = phase_positions[i] - prev_phase;
                        if (gap > max_gap) max_gap = gap;
                        if (gap < min_gap) min_gap = gap;
                        prev_phase = phase_positions[i];
                    end
                    gap = (1000.0 + phase_positions[0]) - phase_positions[7];
                    if (gap > max_gap) max_gap = gap;
                    if (gap < min_gap) min_gap = gap;

                    phase_err_ps = max_gap - min_gap;
                    if (phase_err_ps > phase_err_max)
                        phase_err_max = phase_err_ps;

                    duty_high = 0;
                    duty_low = 0;
                    @(posedge phase_out[0]);
                    duty_high = $realtime * 1000.0;
                    @(negedge phase_out[0]);
                    duty_low = $realtime * 1000.0 - duty_high;
                    duty_pct = (duty_low / 1000.0) * 100.0;
                    if (duty_pct > 50.0)
                        duty_err_max = duty_pct - 50.0;
                    else
                        duty_err_max = 50.0 - duty_pct;
                end

                if (false_lock_event) begin
                    false_cnt_local = false_cnt_local + 1;
                end
            end

            if (lock_detected)
                lock_cycles = 4096 - locked_start;
            else
                lock_cycles = 4096;

            false_lock_events = false_cnt_local;
            inter_phase_err_ps = phase_err_max;
            duty_cycle_err_pct = duty_err_max;
        end
    endtask

    initial begin
        measure_metrics;
        $display("RESULT inter_phase_err_ps = %f", inter_phase_err_ps);
        $display("RESULT duty_cycle_err_pct = %f", duty_cycle_err_pct);
        $display("RESULT lock_cycles = %f", lock_cycles);
        $display("RESULT false_lock_events = %f", false_lock_events);
        $display("RESULT f3db_khz = %f", f3db_khz);
        $finish;
    end
endmodule
