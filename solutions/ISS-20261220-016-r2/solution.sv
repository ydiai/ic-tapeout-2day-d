// Synchronous FIFO with configurable depth/width, registered read (1‑cycle latency)
// Self‑checking testbench generates random back‑pressure traffic and measures
// data_errors, flag_errors, throughput_pct and read_latency_cycles.

module fifo #(parameter W = 8,               // data width
               parameter D = 32)              // depth, power‑area trade‑off
  (input  wire        clk,
   input  wire        rst_n,
   input  wire        wr_en,
   input  wire [W-1:0] wdata,
   input  wire        rd_en,
   output reg  [W-1:0] rdata,
   output wire        full,
   output wire        empty);

  // address width = ceil(log2(D))
  localparam AW = $clog2(D);
  // memory
  reg [W-1:0] mem [0:D-1];
  // write/read pointers with one extra bit for wrap‑around detection
  reg [AW:0] wptr, rptr;
  // fill level (AW+1 bits, safe for subtraction across wrap)
  wire [AW:0] fill = wptr - rptr;
  assign full  = (fill == D);
  assign empty = (fill == 0);

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wptr <= 0;
      rptr <= 0;
      rdata <= 0;
    end else begin
      // write side
      if (wr_en && !full) begin
        mem[wptr[AW-1:0]] <= wdata;
        wptr <= wptr + 1;
      end
      // read side (registered output → 1‑cycle latency)
      if (rd_en && !empty) begin
        rdata <= mem[rptr[AW-1:0]];
        rptr  <= rptr + 1;
      end
    end
  end
endmodule

module tb;
  parameter SEED = 1;
  // DUT interface
  reg        clk = 0, rst_n = 0;
  reg        wr_en = 0, rd_en = 0;
  reg  [7:0] wdata = 0;
  wire [7:0] rdata;
  wire       full, empty;

  // instantiate FIFO (width 8, depth 32 – fits area/power budget)
  fifo #(.W(8), .D(32)) dut (clk, rst_n, wr_en, wdata, rd_en, rdata, full, empty);

  // clock 1.2 GHz → period ≈ 0.833 ns; use #0.5 for simulation convenience
  always #0.5 clk = ~clk;

  // ------------------------------------------------------------
  // Reference model (behavioural, cycle‑accurate)
  // ------------------------------------------------------------
  reg [7:0] model_mem [0:31];
  integer   wp = 0, rp = 0, cnt = 0;
  integer   data_errors = 0, flag_errors = 0;
  integer   pop_cnt = 0, push_cnt = 0;
  integer   i, seed, lat, lat_meas;
  real      thr;

  // drive random traffic, back‑pressure and latency measurement
  initial begin
    seed = SEED;
    #2 rst_n = 1;

    // --------------------------------------------------------
    // Phase 1 : random write/read with back‑pressure
    // --------------------------------------------------------
    for (i = 0; i < 200_000; i = i + 1) begin
      @(negedge clk);
      // random enable probabilities, alternating bias every 20k cycles
      wr_en = ($urandom(seed) % 100) < ((i/20000)%2 ? 30 : 70);
      rd_en = ($urandom(seed) % 100) < ((i/20000)%2 ? 70 : 30);
      wdata = $urandom(seed);
      seed = seed + 1;
    end

    // --------------------------------------------------------
    // Phase 2 : measure read latency (single word)
    // --------------------------------------------------------
    @(negedge clk); wr_en = 1; wdata = 8'hA5;
    @(negedge clk); wr_en = 0; rd_en = 1; lat = 0;
    while (rdata !== 8'hA5 && lat < 10) begin
      @(negedge clk); lat = lat + 1; rd_en = 0;
    end
    lat_meas = lat; // capture latency
    @(negedge clk); rd_en = 0;

    // --------------------------------------------------------
    // Phase 3 : streaming throughput (write+read every cycle)
    // --------------------------------------------------------
    // fill half the FIFO first
    for (i = 0; i < 16; i = i + 1) begin @(negedge clk); wr_en = 1; rd_en = 0; wdata = i; end
    // now sustain full‑rate streaming
    push_cnt = 0; pop_cnt = 0;
    for (i = 0; i < 1000; i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 1; wdata = i[7:0];
    end
    // stop traffic
    @(negedge clk); wr_en = 0; rd_en = 0;

    // --------------------------------------------------------
    // Compute throughput
    // --------------------------------------------------------
    thr = 100.0 * pop_cnt / 1000.0;

    // --------------------------------------------------------
    // Report results
    // --------------------------------------------------------
    $display("RESULT data_errors = %0d", data_errors);
    $display("RESULT flag_errors = %0d", flag_errors);
    $display("RESULT throughput_pct = %f", thr);
    $display("RESULT read_latency_cycles = %0d", lat_meas);
    $finish;
  end

  // ------------------------------------------------------------
  // Reference model update (posedge) – mirrors DUT behaviour
  // ------------------------------------------------------------
  always @(posedge clk) if (rst_n) begin
    // write side
    if (wr_en && cnt < 32) begin
      model_mem[wp[4:0]] = wdata;
      wp = wp + 1;
      cnt = cnt + 1;
      push_cnt = push_cnt + 1;
    end
    // read side
    if (rd_en && cnt > 0) begin
      if (rdata !== model_mem[rp[4:0]]) data_errors = data_errors + 1;
      rp = rp + 1;
      cnt = cnt - 1;
      pop_cnt = pop_cnt + 1;
    end
  end

  // ------------------------------------------------------------
  // Flag checking (negedge – after DUT registers have settled)
  // ------------------------------------------------------------
  always @(negedge clk) if (rst_n) begin
    if (full  !== (cnt == 32)) flag_errors = flag_errors + 1;
    if (empty !== (cnt == 0 )) flag_errors = flag_errors + 1;
  end
endmodule
