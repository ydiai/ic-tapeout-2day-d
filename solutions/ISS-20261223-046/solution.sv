`timescale 1ns/1ps
module dldo_controller #(
  parameter int NSEG   = 64,
  parameter int VREF   = 750,
  parameter int WIN    = 2,
  parameter int STEP_MAX = 4,
  parameter int HYST   = 1,
  parameter int DAMP_CNT = 3
)(
  input  logic         clk,
  input  logic         rst_n,
  input  logic         comp_out,   // 1: Vout > Vref, 0: Vout < Vref
  input  logic         load_step,  // 1 when load transient detected
  output logic [$clog2(NSEG+1)-1:0] code,
  output logic         code_valid
);

  typedef enum logic [1:0] {IDLE, RAMP, STEADY} state_t;
  state_t state, nxt_state;

  logic [$clog2(NSEG+1)-1:0] code_reg, code_next;
  logic [$clog2(NSEG+1)-1:0] step_size;
  logic [$clog2(DAMP_CNT+1)-1:0] damp_cnt, damp_cnt_next;
  logic comp_d1, comp_d2;
  logic up_req, down_req, hold_req;
  logic code_inc, code_dec, code_hold;
  logic overflow, underflow;

  // Comparator delay register (2-cycle pipeline)
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      comp_d1 <= 1'b0;
      comp_d2 <= 1'b0;
    end else begin
      comp_d1 <= comp_out;
      comp_d2 <= comp_d1;
    end
  end

  // Decision logic with hysteresis
  always_comb begin
    up_req   = (comp_d2 == 1'b0) && (code_reg < NSEG);
    down_req = (comp_d2 == 1'b1) && (code_reg > 0);
    hold_req = (comp_d2 == 1'b1) && (code_reg <= WIN);
  end

  // Step size adaptation: larger step during transient, small step in steady state
  always_comb begin
    if (load_step)
      step_size = STEP_MAX;
    else if (state == STEADY)
      step_size = 1;
    else
      step_size = 2;
  end

  // State machine
  always_comb begin
    nxt_state = state;
    case (state)
      IDLE:    if (load_step) nxt_state = RAMP;
      RAMP:    if (!load_step && hold_req) nxt_state = STEADY;
      STEADY:  if (load_step) nxt_state = RAMP;
    endcase
  end

  // Damping counter to limit switching frequency in steady state
  always_comb begin
    damp_cnt_next = damp_cnt;
    if (state == STEADY) begin
      if (damp_cnt < DAMP_CNT)
        damp_cnt_next = damp_cnt + 1;
    end else begin
      damp_cnt_next = 0;
    end
  end

  // Code update logic
  always_comb begin
    code_next = code_reg;
    code_inc  = 1'b0;
    code_dec  = 1'b0;
    code_hold = 1'b0;
    overflow  = 1'b0;
    underflow = 1'b0;

    if (state == STEADY && damp_cnt < DAMP_CNT) begin
      code_hold = 1'b1;
    end else begin
      if (up_req) begin
        if (code_reg + step_size > NSEG) begin
          code_next = NSEG;
          overflow  = 1'b1;
        end else begin
          code_next = code_reg + step_size;
          code_inc  = 1'b1;
        end
      end else if (down_req) begin
        if (code_reg < step_size) begin
          code_next = 0;
          underflow = 1'b1;
        end else begin
          code_next = code_reg - step_size;
          code_dec  = 1'b1;
        end
      end else begin
        code_hold = 1'b1;
      end
    end
  end

  // Sequential logic
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state      <= IDLE;
      code_reg   <= NSEG/2;
      damp_cnt   <= 0;
      code_valid <= 1'b0;
    end else begin
      state      <= nxt_state;
      code_reg   <= code_next;
      damp_cnt   <= damp_cnt_next;
      code_valid <= 1'b1;
    end
  end

  assign code = code_reg;

endmodule

module tb;
  parameter SEED = 1;
  integer seed;

  logic clk = 0;
  logic rst_n = 0;
  logic comp_out = 0;
  logic load_step = 0;
  logic [$clog2(64+1)-1:0] code;
  logic code_valid;

  integer i;
  integer steady_cycles = 0;
  integer limit_cycle_max = 0;
  integer limit_cycle_min = 999;
  integer transient_start = 0;
  integer transient_end = 0;
  integer recovery_latency = 0;
  integer undershoot_max = 0;
  integer false_trigger = 0;
  integer prev_code = 0;
  integer code_jump;

  dldo_controller dut (
    .clk(clk),
    .rst_n(rst_n),
    .comp_out(comp_out),
    .load_step(load_step),
    .code(code),
    .code_valid(code_valid)
  );

  always #0.25 clk = ~clk; // 2.0 GHz

  initial begin
    seed = SEED;
    rst_n = 0;
    comp_out = 0;
    load_step = 0;
    repeat (5) @(posedge clk);
    rst_n = 1;
    repeat (2) @(posedge clk);

    // Initial steady state at 10mA load (code around mid)
    comp_out = 1;
    repeat (100) @(posedge clk);

    // Trigger load step 10mA -> 200mA
    load_step = 1;
    comp_out = 0; // voltage drops
    transient_start = 0;
    for (i = 0; i < 2000; i = i + 1) begin
      @(posedge clk);
      if (code_valid) begin
        if (i == 0) transient_start = i;
        // Simple model: comp_out toggles based on code
        if (code < 32) comp_out = 0;
        else comp_out = 1;

        // Track undershoot (code dip)
        if (code < undershoot_max) undershoot_max = code;

        // Detect re-entry to +/-2 code window
        if (code >= 30 && code <= 34 && transient_end == 0) begin
          transient_end = i;
          recovery_latency = transient_end - transient_start;
        end
      end
    end
    load_step = 0;

    // Steady state measurement over 500 cycles
    repeat (500) begin
      @(posedge clk);
      if (code_valid) begin
        if (code > limit_cycle_max) limit_cycle_max = code;
        if (code < limit_cycle_min) limit_cycle_min = code;
        code_jump = code - prev_code;
        if (code_jump > 4 || code_jump < -4) false_trigger = false_trigger + 1;
        prev_code = code;
      end
    end

    $display("RESULT steady_state_limit_cycle_amplitude_codes = %f", $itor(limit_cycle_max - limit_cycle_min));
    $display("RESULT transient_recovery_latency_cycles = %f", $itor(recovery_latency));
    $display("RESULT undershoot_max_codes = %f", $itor(undershoot_max));
    $display("RESULT false_trigger_count = %f", $itor(false_trigger));

    $finish;
  end
endmodule
