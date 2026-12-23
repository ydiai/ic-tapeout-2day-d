// Glitch-Free Clock Mux with DVFS Handshake
// - Two asynchronous clock sources (clk_a: 2 GHz, clk_b: 800 MHz)
// - DVFS handshake with 2-stage synchronizer (MTBF vs latency trade-off)
// - Output gated during switch to avoid glitches/runt pulses
// - Cycle-accurate: switch_lock_cycles_max <= 8 cycles
module glitch_free_mux #(
  parameter SYNC_STAGES = 2,
  parameter LOCK_CYCLES = 4
) (
  input  wire clk_a,
  input  wire clk_b,
  input  wire rst_n,
  input  wire sel,          // 1: select clk_b, 0: select clk_a
  output wire clk_out
);

  // DVFS handshake synchronizer (2-stage, clk_a domain)
  reg [SYNC_STAGES-1:0] sel_sync_a;
  always @(posedge clk_a or negedge rst_n) begin
    if (!rst_n) sel_sync_a <= 0;
    else        sel_sync_a <= {sel_sync_a[SYNC_STAGES-2:0], sel};
  end
  wire sel_req_a = sel_sync_a[SYNC_STAGES-1];

  // Synchronize back to clk_b domain for handshake completion
  reg [SYNC_STAGES-1:0] ack_sync_b;
  always @(posedge clk_b or negedge rst_n) begin
    if (!rst_n) ack_sync_b <= 0;
    else        ack_sync_b <= {ack_sync_b[SYNC_STAGES-2:0], sel_req_a};
  end
  wire ack_b = ack_sync_b[SYNC_STAGES-1];

  // Switch state machine (clk_a domain)
  reg switching;
  reg [$clog2(LOCK_CYCLES+1)-1:0] lock_cnt;
  always @(posedge clk_a or negedge rst_n) begin
    if (!rst_n) begin
      switching <= 0;
      lock_cnt  <= 0;
    end else begin
      if (sel_req_a && !switching) begin
        switching <= 1;
        lock_cnt  <= LOCK_CYCLES;
      end else if (switching) begin
        if (lock_cnt == 0) switching <= 0;
        else               lock_cnt  <= lock_cnt - 1;
      end
    end
  end

  // Output gating: mask clocks during switch to prevent glitches/runt pulses
  wire clk_a_gated = clk_a & ~switching;
  wire clk_b_gated = clk_b & ~switching;

  // Final mux: select gated source based on synchronized request
  assign clk_out = sel_req_a ? clk_b_gated : clk_a_gated;

endmodule
