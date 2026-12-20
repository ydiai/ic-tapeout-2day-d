module sync_fifo #(
  parameter WIDTH = 16,
  parameter DEPTH = 32
) (
  input  wire             clk,
  input  wire             rst_n,
  input  wire             wr_en,
  input  wire [WIDTH-1:0] wdata,
  input  wire             rd_en,
  output reg  [WIDTH-1:0] rdata,
  output wire             full,
  output wire             empty
);
  localparam AW = $clog2(DEPTH);

  reg [WIDTH-1:0] mem [0:DEPTH-1];
  reg [AW:0] wptr;
  reg [AW:0] rptr;

  wire [AW:0] fill = wptr - rptr;
  assign full  = (fill == DEPTH);
  assign empty = (fill == 0);

  wire wr_valid = wr_en && !full;
  wire rd_valid = rd_en && !empty;

  integer i;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wptr  <= 0;
      rptr  <= 0;
      rdata <= 0;
    end else begin
      if (wr_valid) begin
        mem[wptr[AW-1:0]] <= wdata;
        wptr <= wptr + 1'b1;
      end
      if (rd_valid) begin
        rdata <= mem[rptr[AW-1:0]];
        rptr <= rptr + 1'b1;
      end
    end
  end
endmodule

module tb;
  parameter SEED = 1;
  localparam WIDTH = 16;
  localparam DEPTH = 32;

  reg clk = 0;
  reg rst_n = 0;
  reg wr_en = 0;
  reg rd_en = 0;
  reg [WIDTH-1:0] wdata = 0;
  wire [WIDTH-1:0] rdata;
  wire full, empty;

  sync_fifo #(.WIDTH(WIDTH), .DEPTH(DEPTH)) dut (
    .clk(clk),
    .rst_n(rst_n),
    .wr_en(wr_en),
    .wdata(wdata),
    .rd_en(rd_en),
    .rdata(rdata),
    .full(full),
    .empty(empty)
  );

  always #2.5 clk = ~clk;

  // Reference Model
  reg [WIDTH-1:0] queue_mem [0:DEPTH-1];
  integer q_wptr = 0;
  integer q_rptr = 0;
  integer q_count = 0;

  reg do_wr, do_rd, last_rd = 0;
  reg [WIDTH-1:0] exp_rdata;
  integer total_pops = 0;
  integer data_errors = 0;
  integer flag_errors = 0;
  integer i, seed_val, p0, p1;
  real throughput_pct;
  integer read_latency_cycles;

  always @(posedge clk) begin
    if (!rst_n) begin
      q_wptr <= 0;
      q_rptr <= 0;
      q_count <= 0;
      last_rd <= 0;
      exp_rdata <= 0;
    end else begin
      do_rd = rd_en && (q_count > 0);
      do_wr = wr_en && (q_count < DEPTH);

      last_rd <= do_rd;
      if (do_rd) begin
        exp_rdata <= queue_mem[q_rptr % DEPTH];
        q_rptr <= q_rptr + 1;
        total_pops <= total_pops + 1;
      end
      if (do_wr) begin
        queue_mem[q_wptr % DEPTH] <= wdata;
        q_wptr <= q_wptr + 1;
      end
      q_count <= q_count + do_wr - do_rd;
    end
  end

  always @(negedge clk) begin
    if (rst_n) begin
      if (full !== (q_count == DEPTH)) flag_errors = flag_errors + 1;
      if (empty !== (q_count == 0))    flag_errors = flag_errors + 1;
      if (last_rd && (rdata !== exp_rdata)) data_errors = data_errors + 1;
    end
  end

  initial begin
    seed_val = SEED;
    #20 rst_n = 1;

    // Phase 1: 100,000 cycles backpressure & random bursts
    for (i = 0; i < 100000; i = i + 1) begin
      @(negedge clk);
      wr_en = ($urandom(seed_val) % 100) < ((i / 2500) % 2 ? 25 : 85);
      rd_en = ($urandom(seed_val) % 100) < ((i / 2500) % 2 ? 85 : 25);
      wdata = $urandom(seed_val) & 16'hFFFF;
      seed_val = seed_val + 1;
    end

    // Mid-stream reset test
    @(negedge clk); wr_en = 0; rd_en = 0;
    rst_n = 0;
    repeat (5) @(negedge clk);
    rst_n = 1;
    repeat (5) @(negedge clk);

    // Drain FIFO completely
    @(negedge clk); wr_en = 0; rd_en = 1;
    while (!empty) @(negedge clk);
    rd_en = 0;
    repeat (5) @(negedge clk);

    // Phase 2: Measure Read Latency
    @(negedge clk);
    wr_en = 1;
    wdata = 16'h5AA5;
    @(negedge clk);
    wr_en = 0;
    rd_en = 1;
    read_latency_cycles = 0;
    while (rdata !== 16'h5AA5 && read_latency_cycles < 10) begin
      @(negedge clk);
      rd_en = 0;
      read_latency_cycles = read_latency_cycles + 1;
    end

    // Phase 3: Steady-state continuous simultaneous write/read throughput test
    repeat (5) @(negedge clk);
    for (i = 0; i < (DEPTH / 2); i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 0; wdata = i;
    end
    @(negedge clk);
    p0 = total_pops;
    for (i = 0; i < 5000; i = i + 1) begin
      @(negedge clk);
      wr_en = 1; rd_en = 1; wdata = i + 100;
    end
    p1 = total_pops;
    @(negedge clk); wr_en = 0; rd_en = 0;
    throughput_pct = 100.0 * (p1 - p0) / 5000.0;

    $display("RESULT data_errors = %0d", data_errors);
    $display("RESULT flag_errors = %0d", flag_errors);
    $display("RESULT throughput_pct = %f", throughput_pct);
    $display("RESULT read_latency_cycles = %0d", read_latency_cycles);
    $finish;
  end
endmodule
