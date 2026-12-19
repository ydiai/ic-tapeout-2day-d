// Synchronous FIFO (depth 16, width 8, registered read data -> 1-cycle read latency) + self-checking testbench
module fifo #(parameter W = 8, parameter D = 16) (
  input clk, input rst_n, input wr_en, input [W-1:0] wdata, input rd_en,
  output reg [W-1:0] rdata, output full, output empty);
  localparam AW = $clog2(D);
  reg [W-1:0] mem [0:D-1];
  reg [AW:0] wptr, rptr;
  wire [AW:0] fill = wptr - rptr;        // keep the subtraction in AW+1 bits (wrap-around safe)
  assign full  = (fill == D);
  assign empty = (fill == 0);
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin wptr <= 0; rptr <= 0; rdata <= 0; end
    else begin
      if (wr_en && !full) begin mem[wptr[AW-1:0]] <= wdata; wptr <= wptr + 1; end
      if (rd_en && !empty) begin rdata <= mem[rptr[AW-1:0]]; rptr <= rptr + 1; end
    end
  end
endmodule

module tb;
  parameter SEED = 1;
  reg clk = 0, rst_n = 0, wr_en = 0, rd_en = 0;
  reg [7:0] wdata = 0;
  wire [7:0] rdata; wire full, empty;
  fifo dut(clk, rst_n, wr_en, wdata, rd_en, rdata, full, empty);
  always #5 clk = ~clk;

  // ---- cycle-accurate reference model: inputs are driven at negedge, model and DUT both consume them at posedge ----
  reg [7:0] model [0:15];
  integer wp = 0, rp = 0, count = 0, pops = 0;
  reg do_wr, do_rd, last_pop = 0;
  reg [7:0] exp_last;
  integer data_errors = 0, flag_errors = 0, i, seed, lat, p0, p1;
  real thr;
  always @(posedge clk) if (rst_n) begin
    do_wr = wr_en && count < 16;
    do_rd = rd_en && count > 0;
    last_pop = do_rd;
    if (do_rd) begin exp_last = model[rp % 16]; rp = rp + 1; pops = pops + 1; end
    if (do_wr) begin model[wp % 16] = wdata; wp = wp + 1; end
    count = count + do_wr - do_rd;
  end
  // outputs are checked at the following negedge (DUT registers have settled)
  always @(negedge clk) if (rst_n) begin
    if (full  !== (count == 16)) flag_errors = flag_errors + 1;
    if (empty !== (count == 0))  flag_errors = flag_errors + 1;
    if (last_pop && rdata !== exp_last) data_errors = data_errors + 1;
  end

  initial begin
    seed = SEED;
    #22 rst_n = 1;
    // phase 1: random traffic (fills and drains the FIFO many times)
    for (i = 0; i < 6000; i = i + 1) begin
      @(negedge clk);
      wr_en = ($urandom(seed) % 100) < ((i / 1000) % 2 ? 30 : 70);
      rd_en = ($urandom(seed) % 100) < ((i / 1000) % 2 ? 70 : 30);
      wdata = $urandom(seed);
      seed = seed + 1;
    end
    // drain
    @(negedge clk); wr_en = 0; rd_en = 1;
    repeat (40) @(negedge clk);
    rd_en = 0;
    // phase 2: read latency (write one word, then one read request; count cycles until data is visible)
    @(negedge clk); wr_en = 1; wdata = 8'h5A;
    @(negedge clk); wr_en = 0; rd_en = 1;
    @(negedge clk); rd_en = 0;
    @(negedge clk); wr_en = 1; wdata = 8'hA5;
    @(negedge clk); wr_en = 0;
    @(negedge clk); rd_en = 1; lat = 0;
    while (rdata !== 8'hA5 && lat < 10) begin @(negedge clk); rd_en = 0; lat = lat + 1; end
    // phase 3: streaming throughput (write+read every cycle once half full)
    repeat (4) @(negedge clk);
    for (i = 0; i < 8; i = i + 1) begin @(negedge clk); wr_en = 1; rd_en = 0; wdata = i; end
    p0 = pops;
    for (i = 0; i < 1000; i = i + 1) begin @(negedge clk); wr_en = 1; rd_en = 1; wdata = i; end
    p1 = pops;
    @(negedge clk); wr_en = 0; rd_en = 0;
    thr = 100.0 * (p1 - p0) / 1000.0;
    $display("RESULT data_errors = %0d", data_errors);
    $display("RESULT flag_errors = %0d", flag_errors);
    $display("RESULT throughput_pct = %f", thr);
    $display("RESULT read_latency_cycles = %0d", lat);
    $finish;
  end
endmodule
