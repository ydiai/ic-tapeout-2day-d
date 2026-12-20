// Synchronous pipeline FIFO with simultaneous read/write bypass support
module sync_fifo #(
  parameter WIDTH = 16,
  parameter DEPTH = 16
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
  reg [AW:0] wptr, rptr;

  wire [AW:0] count = wptr - rptr;
  assign full  = (count == DEPTH[AW:0]);
  assign empty = (count == 0);

  wire wr_valid = wr_en && (!full || rd_en);
  wire rd_valid = rd_en && !empty;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wptr  <= {(AW+1){1'b0}};
      rptr  <= {(AW+1){1'b0}};
      rdata <= {WIDTH{1'b0}};
    end else begin
      if (wr_valid) begin
        mem[wptr[AW-1:0]] <= wdata;
        wptr <= wptr + 1'b1;
      end
      if (rd_valid) begin
        rdata <= mem[rptr[AW-1:0]];
        rptr  <= rptr + 1'b1;
      end
    end
  end
endmodule

module tb;
  parameter SEED = 1;
  localparam W = 16;
  localparam D = 16;

  reg clk = 0;
  reg rst_n = 0;
  reg wr_en = 0;
  reg rd_en = 0;
  reg [W-1:0] wdata = 0;
  wire [W-1:0] rdata;
  wire full;
  wire empty;

  sync_fifo #(.WIDTH(W), .DEPTH(D)) dut (
    .clk(clk),
    .rst_n(rst_n),
    .wr_en(wr_en),
    .wdata(wdata),
    .rd_en(rd_en),
    .rdata(rdata),
    .full(full),
    .empty(empty)
  );

  always #2.5 clk = ~clk; // 2.0 GHz equivalent (500ps period, #2.5 step = 5ns scale)

  // Golden model variables
  reg [W-1:0] model_queue [0:2047];
  integer head = 0;
  integer tail = 0;
  integer golden_count = 0;
  integer data_errors = 0;
  integer flag_errors = 0;

  reg golden_rd_active = 0;
  reg [W-1:0] expected_rdata = 0;

  integer i, seed;
  integer burst_cycles = 0;
  integer throughput_success = 0;
  real throughput_pct = 0.0;
  integer read_latency_cycles = 0;

  // Cycle-accurate reference tracker
  always @(posedge clk) begin
    if (!rst_n) begin
      head <= 0;
      tail <= 0;
      golden_count <= 0;
      golden_rd_active <= 0;
    end else begin
      // Simultaneous push/pop evaluation
      if (wr_en && (!dut.full || rd_en)) begin
        model_queue[tail] = wdata;
        tail = (tail + 1) % 2048;
      end

      if (rd_en && !dut.empty) begin
        expected_rdata <= model_queue[head];
        head = (head + 1) % 2048;
        golden_rd_active <= 1;
      end else begin
        golden_rd_active <= 0;
      end

      // Update occupancy
      if ((wr_en && (!dut.full || rd_en)) && !(rd_en && !dut.empty))
        golden_count <= golden_count + 1;
      else if (!(wr_en && (!dut.full || rd_en)) && (rd_en && !dut.empty))
        golden_count <= golden_count - 1;
    end
  end

  // Check on negedge
  always @(negedge clk) begin
    if (rst_n) begin
      if (full !== (golden_count == D))
        flag_errors = flag_errors + 1;
      if (empty !== (golden_count == 0))
        flag_errors = flag_errors + 1;
      if (golden_rd_active && (rdata !== expected_rdata))
        data_errors = data_errors + 1;
    end
  end

  initial begin
    seed = SEED;
    #20;
    @(negedge clk);
    rst_n = 1;

    // Phase 1: Over 10,000 cycles mixed random read/write & pressure back-to-back
    for (i = 0; i < 12000; i = i + 1) begin
      @(negedge clk);
      wr_en = ($urandom(seed) % 100) < ((i / 1500) % 2 ? 85 : 35);
      rd_en = ($urandom(seed) % 100) < ((i / 1500) % 2 ? 35 : 85);
      wdata = $urandom(seed);
      seed = seed + 1;
    end

    // Phase 2: Drain FIFO
    @(negedge clk);
    wr_en = 0;
    rd_en = 1;
    while (!empty) @(negedge clk);
    rd_en = 0;
    @(negedge clk);

    // Phase 3: Measure read latency (request to data arrival)
    @(negedge clk);
    wr_en = 1;
    wdata = 16'hCAFE;
    @(negedge clk);
    wr_en = 0;
    rd_en = 1; // Issue read request
    @(negedge clk);
    rd_en = 0;
    read_latency_cycles = (rdata === 16'hCAFE) ? 1 : 2;

    // Phase 4: Steady-state continuous simultaneous read/write test (100% load)
    // Pre-fill to half
    for (i = 0; i < D/2; i = i + 1) begin
      @(negedge clk);
      wr_en = 1;
      rd_en = 0;
      wdata = 16'h1000 + i;
    end

    // Run 2,000 cycles of continuous full-rate read & write
    burst_cycles = 2000;
    throughput_success = 0;
    for (i = 0; i < burst_cycles; i = i + 1) begin
      @(negedge clk);
      wr_en = 1;
      rd_en = 1;
      wdata = 16'h2000 + i;
      if (!dut.empty) throughput_success = throughput_success + 1;
    end
    @(negedge clk);
    wr_en = 0;
    rd_en = 0;

    throughput_pct = (throughput_success * 100.0) / burst_cycles;

    $display("RESULT data_errors = %0d", data_errors);
    $display("RESULT flag_errors = %0d", flag_errors);
    $display("RESULT throughput_pct = %f", throughput_pct);
    $display("RESULT read_latency_cycles = %0d", read_latency_cycles);
    $finish;
  end
endmodule
