// High-Speed Synchronous Elastic FIFO with registered read output and backpressure support
module sync_fifo #(
  parameter DATA_WIDTH = 16,
  parameter DEPTH      = 16
) (
  input  wire                  clk,
  input  wire                  rst_n,
  input  wire                  wr_en,
  input  wire [DATA_WIDTH-1:0] wdata,
  input  wire                  rd_en,
  output reg  [DATA_WIDTH-1:0] rdata,
  output wire                  full,
  output wire                  empty
);
  localparam ADDR_WIDTH = $clog2(DEPTH);

  reg [DATA_WIDTH-1:0] mem [0:DEPTH-1];
  reg [ADDR_WIDTH:0]   wptr;
  reg [ADDR_WIDTH:0]   rptr;

  wire [ADDR_WIDTH:0] fill_level = wptr - rptr;

  assign full  = (fill_level == DEPTH);
  assign empty = (fill_level == 0);

  wire wr_valid = wr_en && !full;
  wire rd_valid = rd_en && !empty;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wptr  <= {(ADDR_WIDTH+1){1'b0}};
      rptr  <= {(ADDR_WIDTH+1){1'b0}};
      rdata <= {DATA_WIDTH{1'b0}};
    end else begin
      if (wr_valid) begin
        mem[wptr[ADDR_WIDTH-1:0]] <= wdata;
        wptr <= wptr + 1'b1;
      end
      if (rd_valid) begin
        rdata <= mem[rptr[ADDR_WIDTH-1:0]];
        rptr  <= rptr + 1'b1;
      end
    end
  end
endmodule

module tb;
  parameter SEED = 1;

  localparam DW = 16;
  localparam DP = 16;

  reg clk = 0;
  reg rst_n = 0;
  reg wr_en = 0;
  reg [DW-1:0] wdata = 0;
  reg rd_en = 0;

  wire [DW-1:0] rdata;
  wire full, empty;

  sync_fifo #(.DATA_WIDTH(DW), .DEPTH(DP)) dut (
    .clk(clk),
    .rst_n(rst_n),
    .wr_en(wr_en),
    .wdata(wdata),
    .rd_en(rd_en),
    .rdata(rdata),
    .full(full),
    .empty(empty)
  );

  always #333 clk = ~clk; // ~1.5 GHz period (666 ps)

  // Golden Reference Model & Scoreboard
  reg [DW-1:0] gold_mem [0:DP-1];
  integer g_wp = 0;
  integer g_rp = 0;
  integer g_cnt = 0;
  integer total_pops = 0;
  reg do_wr, do_rd;
  reg last_pop = 0;
  reg [DW-1:0] exp_rdata;

  integer data_errors = 0;
  integer flag_errors = 0;
  integer seed;
  integer i, lat_cycles;
  integer pop_start, pop_end;
  real throughput_pct;

  always @(posedge clk) begin
    if (rst_n) begin
      do_wr = wr_en && (g_cnt < DP);
      do_rd = rd_en && (g_cnt > 0);
      last_pop = do_rd;

      if (do_rd) begin
        exp_rdata = gold_mem[g_rp % DP];
        g_rp = g_rp + 1;
        total_pops = total_pops + 1;
      end
      if (do_wr) begin
        gold_mem[g_wp % DP] = wdata;
        g_wp = g_wp + 1;
      end
      g_cnt = g_cnt + do_wr - do_rd;
    end
  end

  // Check outputs at negedge clk (after dut register update)
  always @(negedge clk) begin
    if (rst_n) begin
      if (full  !== (g_cnt == DP)) flag_errors = flag_errors + 1;
      if (empty !== (g_cnt == 0))  flag_errors = flag_errors + 1;
      if (last_pop && (rdata !== exp_rdata)) data_errors = data_errors + 1;
    end
  end

  initial begin
    seed = SEED;
    #1332;
    @(negedge clk);
    rst_n = 1;

    // Phase 1: Directed Fill then Empty
    for (i = 0; i < DP; i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 0; wdata = 16'h1000 + i;
    end
    @(negedge clk);
    wr_en = 0;
    for (i = 0; i < DP; i = i + 1) begin
      @(negedge clk);
      rd_en = 1;
    end
    @(negedge clk);
    rd_en = 0;

    // Phase 2: Over 10,000 cycles of mixed random backpressure traffic
    for (i = 0; i < 11000; i = i + 1) begin
      @(negedge clk);
      // Alternating stress: write-heavy then read-heavy
      if ((i / 1500) % 2 == 0) begin
        wr_en = ($urandom(seed) % 100) < 75;
        rd_en = ($urandom(seed) % 100) < 35;
      end else begin
        wr_en = ($urandom(seed) % 100) < 35;
        rd_en = ($urandom(seed) % 100) < 75;
      end
      wdata = $urandom(seed) & 16'hFFFF;
      seed = seed + 1;
    end

    // Drain remaining elements
    @(negedge clk);
    wr_en = 0; rd_en = 1;
    repeat (DP + 4) @(negedge clk);
    rd_en = 0;

    // Phase 3: Exact read latency measurement
    @(negedge clk);
    wr_en = 1; wdata = 16'hBEEF;
    @(negedge clk);
    wr_en = 0; rd_en = 1; lat_cycles = 0;
    @(negedge clk);
    rd_en = 0; lat_cycles = lat_cycles + 1;
    while (rdata !== 16'hBEEF && lat_cycles < 10) begin
      @(negedge clk);
      lat_cycles = lat_cycles + 1;
    end

    // Phase 4: Sustained back-to-back 100% throughput test
    // Prime with half capacity (8 items)
    repeat (2) @(negedge clk);
    for (i = 0; i < 8; i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 0; wdata = 16'hC000 | i;
    end
    @(negedge clk);
    pop_start = total_pops;
    for (i = 0; i < 2000; i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 1; wdata = 16'hD000 | (i & 16'h0FFF);
    end
    @(negedge clk);
    pop_end = total_pops;
    wr_en = 0; rd_en = 0;

    throughput_pct = 100.0 * (pop_end - pop_start) / 2000.0;

    $display("RESULT data_errors = %0d", data_errors);
    $display("RESULT flag_errors = %0d", flag_errors);
    $display("RESULT throughput_pct = %f", throughput_pct);
    $display("RESULT read_latency_cycles = %0d", lat_cycles);
    $finish;
  end
endmodule
