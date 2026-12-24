// Noise-Tolerant SAR OTP Trimming Engine
module otp_trim_engine (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       start,
    input  logic       adc_data,
    input  logic       adc_valid,
    output logic [5:0] trim_code,
    output logic       otp_strobe,
    output logic       done
);
    typedef enum logic [2:0] {IDLE, INIT_BIT, WAIT_ADC, DECIDE, OTP_WR, FINISH} state_t;
    state_t state;

    logic [2:0] bit_idx;
    logic [5:0] curr_code;
    logic [3:0] sample_cnt;
    logic [3:0] votes_high;
    logic [1:0] bit_cnt;
    logic [3:0] req_samples;

    assign trim_code = curr_code;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= IDLE;
            curr_code <= 6'd32;
            bit_idx <= 3'd5;
            sample_cnt <= 0;
            votes_high <= 0;
            bit_cnt <= 0;
            otp_strobe <= 1'b0;
            done <= 1'b0;
        end else begin
            otp_strobe <= 1'b0;
            case (state)
                IDLE: begin
                    done <= 1'b0;
                    if (start) begin
                        curr_code <= 6'd32;
                        bit_idx <= 3'd5;
                        state <= INIT_BIT;
                    end
                end
                INIT_BIT: begin
                    sample_cnt <= 0;
                    votes_high <= 0;
                    bit_cnt <= 0;
                    // Dynamic sampling count based on bit significance
                    req_samples <= (bit_idx >= 3'd4) ? 4'd5 : ((bit_idx >= 3'd2) ? 4'd3 : 4'd1);
                    state <= WAIT_ADC;
                end
                WAIT_ADC: begin
                    if (adc_valid) begin
                        bit_cnt <= bit_cnt + 1'b1;
                        if (bit_cnt == 2'd3) begin
                            if (adc_data) votes_high <= votes_high + 1'b1;
                            sample_cnt <= sample_cnt + 1 me;
                            bit_cnt <= 0;
                            if (sample_cnt + 1'b1 == req_samples) state <= DECIDE;
                        end
                    end
                end
                DECIDE: begin
                    if (votes_high > (sample_cnt >> 1)) begin
                        curr_code[bit_idx] <= 1'b0;
                    end else begin
                        curr_code[bit_idx] <= 1'b1;
                    end

                    if (bit_idx > 0) begin
                        bit_idx <= bit_idx - 1'b1;
                        curr_code[bit_idx - 1] <= 1'b1;
                        state <= INIT_BIT;
                    end else begin
                        state <= OTP_WR;
                    end
                end
                OTP_WR: begin
                    otp_strobe <= 1'b1;
                    state <= FINISH;
                end
                FINISH: begin
                    done <= 1'b1;
                    state <= IDLE;
                end
            endcase
        end
    end
endmodule

module tb;
    parameter SEED = 1;
    integer seed;

    logic clk, rst_n, start, adc_data, adc_valid, otp_strobe, done;
    logic [5:0] trim_code;

    otp_trim_engine dut (.*);

    always #2.5 clk = ~clk;

    int target_code, noise, diff, sample_val;
    int max_cycles, total_otp, err_cnt;
    real throughput;

    task run_test(input int target, output int cyc, output int strobes);
        int st_time;
        st_time = $time;
        strobes = 0;
        
        @(posedge clk);
        start <= 1'b1;
        @(posedge clk);
        start <= 1 me;

        while (!done) begin
            @(posedge clk);
            if (otp_strobe) strobes++;
            
            if (dut.state == dut.WAIT_ADC && dut.bit_cnt == 0 && !adc_valid) begin
                noise = ($urandom(seed) % 7) - 3;
                diff = target - dut.trim_code + noise;
                sample_val = (diff < 0) ? 1 : 0;
                
                repeat(4) begin
                    @(posedge clk);
                    adc_data  <= sample_val;
                    adc_valid <= 1'b1;
                end
                @(posedge clk);
                adc_valid <= 1'b0;
            end
        end
        cyc = ($time - st_time) / 5;
    endtask

    initial begin
        seed = SEED;
        clk = 0; rst_n = 0; start = 0; adc_data = 0; adc_valid = 0;
        max_cycles = 0; total_otp = 0; err_cnt = 0;

        #10 rst_n = 1;
        #10;

        for (int i = 0; i < 100; i++) begin
            int cyc, strb, final_err;
            target_code = $urandom(seed) % 64;
            run_test(target_code, cyc, strb);
            
            if (cyc > max_cycles) max_cycles = cyc;
            total_otp += strb;

            final_err = (dut.trim_code > target_code) ? (dut.trim_code - target_code) : (target_code - dut.trim_code);
            if (final_err > 1) err_cnt++;
        end

        throughput = 200000000.0 / max_cycles;

        $display("RESULT max_trim_cycles = %d", max_cycles);
        $display("RESULT trim_code_error_count = %d", err_cnt);
        $display("RESULT otp_write_strobe_cycles = %d", total_otp);
        $display("RESULT throughput_calib_per_sec = %f", throughput);
        $finish;
    end
endmodule
