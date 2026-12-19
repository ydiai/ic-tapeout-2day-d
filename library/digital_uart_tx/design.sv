// UART transmitter (8N1, valid/ready handshake, CLKS_PER_BIT=8) + self-checking receiver-monitor testbench
module uart_tx #(parameter CPB = 8) (
  input clk, input rst_n, input [7:0] data, input valid, output ready, output reg tx);
  localparam IDLE = 0, SEND = 1;
  reg state; reg [3:0] bitn; reg [9:0] shreg; reg [$clog2(CPB)-1:0] cnt;
  assign ready = (state == IDLE);
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin state <= IDLE; tx <= 1; bitn <= 0; cnt <= 0; shreg <= 10'h3FF; end
    else case (state)
      IDLE: begin tx <= 1; if (valid) begin shreg <= {1'b1, data, 1'b0}; state <= SEND; bitn <= 0; cnt <= 0; tx <= 0; end end
      SEND: begin
        if (cnt == CPB - 1) begin
          cnt <= 0;
          if (bitn == 9) begin state <= IDLE; tx <= 1; end
          else begin bitn <= bitn + 1; tx <= shreg[bitn + 1]; end
        end else cnt <= cnt + 1;
      end
    endcase
  end
endmodule

module tb;
  parameter SEED = 1;
  localparam CPB = 8;
  reg clk = 0, rst_n = 0, valid = 0; reg [7:0] data = 0;
  wire ready, tx;
  uart_tx #(CPB) dut(clk, rst_n, data, valid, ready, tx);
  always #5 clk = ~clk;

  integer seed, i, k, nbytes = 300, data_errors = 0, frame_errors = 0, period_errors = 0, sent = 0;
  integer t_start, t_end, last_edge_cycle, cyc = 0, d;
  reg [7:0] txq [0:511]; reg [7:0] rx;
  integer rxn = 0;
  always @(posedge clk) cyc = cyc + 1;

  // monitor: detect start bit falling edge, sample each bit in the middle, check bit boundaries are multiples of CPB
  reg prev = 1;
  always @(posedge clk) begin
    if (rst_n && prev == 1 && tx == 0) begin : rxblk
      integer n;
      repeat (CPB/2) @(posedge clk);                  // middle of start bit
      if (tx !== 0) frame_errors = frame_errors + 1;
      for (n = 0; n < 8; n = n + 1) begin repeat (CPB) @(posedge clk); rx[n] = tx; end
      repeat (CPB) @(posedge clk);                    // stop bit
      if (tx !== 1) frame_errors = frame_errors + 1;
      if (rx !== txq[rxn]) data_errors = data_errors + 1;
      rxn = rxn + 1;
    end
    prev = tx;
  end
  // bit-period check: every edge of tx must be a multiple of CPB cycles after the previous start-bit edge
  integer t_sb = 0; reg ptx = 1;
  always @(posedge clk) begin
    if (rst_n) begin
      if (ptx == 1 && tx == 0) t_sb = cyc;
      else if (ptx != tx && ((cyc - t_sb) % CPB) != 0) period_errors = period_errors + 1;
    end
    ptx = tx;
  end

  initial begin
    seed = SEED;
    #22 rst_n = 1;
    t_start = 0;
    for (i = 0; i < nbytes; i = i + 1) begin
      @(negedge clk);
      while (!ready) @(negedge clk);
      d = $urandom(seed); seed = seed + 1;
      data = d[7:0]; txq[i] = d[7:0]; valid = 1;
      if (i == 0) t_start = cyc;
      @(negedge clk); valid = 0;
      if ($urandom(seed) % 4 == 0) repeat ($urandom(seed) % 20) @(negedge clk);   // random idle gaps
      seed = seed + 1;
    end
    repeat (CPB * 12) @(negedge clk);
    $display("RESULT data_errors = %0d", data_errors + (nbytes - rxn));
    $display("RESULT frame_errors = %0d", frame_errors);
    $display("RESULT bit_period_errors = %0d", period_errors);
    $finish;
  end
endmodule
