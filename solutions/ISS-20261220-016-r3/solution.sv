// Synchronous FIFO with configurable depth/width, registered read (1‑cycle latency)
// Self‑checking testbench measures data_errors, flag_errors, throughput_pct and read_latency_cycles
module fifo #(parameter W = 8,               // data width
               parameter D = 32)              // depth (must be power‑of‑2 for simple pointer wrap)
(
    input  logic        clk,
    input  logic        rst_n,
    input  logic        wr_en,
    input  logic [W-1:0] wdata,
    input  logic        rd_en,
    output logic [W-1:0] rdata,
    output logic        full,
    output logic        empty
);
    // address width = log2(depth)
    localparam AW = $clog2(D);
    // memory array
    logic [W-1:0] mem [0:D-1];
    // write/read pointers with one extra bit for full/empty detection
    logic [AW:0] wptr, rptr;
    // fill level (wrap‑around safe)
    logic [AW:0] fill = wptr - rptr;

    assign full  = (fill == D);
    assign empty = (fill == 0);

    // synchronous read/write, registered output
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wptr  <= '0;
            rptr  <= '0;
            rdata <= '0;
        end else begin
            // write side
            if (wr_en && !full) begin
                mem[wptr[AW-1:0]] <= wdata;
                wptr <= wptr + 1'b1;
            end
            // read side
            if (rd_en && !empty) begin
                rdata <= mem[rptr[AW-1:0]];
                rptr  <= rptr + 1'b1;
            end
        end
    end
endmodule

module tb;
    // seed for reproducible pseudo‑random stimulus
    parameter SEED = 1;
    // clock generation (period = 10 time units)
    logic clk = 0;
    always #5 clk = ~clk;

    // DUT signals
    logic rst_n = 0;
    logic wr_en = 0, rd_en = 0;
    logic [7:0] wdata = 0;
    logic [7:0] rdata;
    logic full, empty;

    // instantiate FIFO (depth 32, width 8)
    fifo #(.W(8), .D(32)) dut (
        .clk   (clk),
        .rst_n (rst_n),
        .wr_en (wr_en),
        .wdata (wdata),
        .rd_en (rd_en),
        .rdata (rdata),
        .full  (full),
        .empty (empty)
    );

    // reference model (behavioural, same depth/width)
    logic [7:0] model_mem [0:31];
    integer    model_wp = 0, model_rp = 0;
    integer    model_cnt = 0;          // number of valid entries
    integer    data_errors = 0;
    integer    flag_errors = 0;
    integer    pop_cnt = 0;            // successful reads
    integer    i, seed, lat, lat_cnt;
    real       thr;
    // flags for checking data on the cycle after a read
    logic      rd_done = 0;
    logic [7:0] expected_data;

    // stimulus generator
    initial begin
        seed = SEED;
        #22 rst_n = 1;                     // release reset after a few cycles

        // --------------------------------------------------------------
        // Phase 1 : random traffic (fills and drains many times)
        // --------------------------------------------------------------
        for (i = 0; i < 6000; i = i + 1) begin
            @(negedge clk);
            // probability toggles every 1000 cycles to stress both sides
            wr_en = ($urandom(seed) % 100) < ((i / 1000) % 2 ? 30 : 70);
            rd_en = ($urandom(seed) % 100) < ((i / 1000) % 2 ? 70 : 30);
            wdata = $urandom(seed);
            seed = seed + 1;
        end

        // --------------------------------------------------------------
        // Phase 2 : read‑latency measurement (single write then read)
        // --------------------------------------------------------------
        // write a known word
        @(negedge clk); wr_en = 1; wdata = 8'hA5;
        @(negedge clk); wr_en = 0;
        // issue read request
        @(negedge clk); rd_en = 1; lat_cnt = 0;
        // wait until data appears (max 10 cycles)
        while (rdata !== 8'hA5 && lat_cnt < 10) begin
            @(negedge clk);
            rd_en = 0;
            lat_cnt = lat_cnt + 1;
        end
        // capture latency
        lat = lat_cnt;

        // --------------------------------------------------------------
        // Phase 3 : streaming throughput (continuous write+read)
        // --------------------------------------------------------------
        // pre‑fill half the FIFO
        repeat (16) @(negedge clk) begin
            wr_en = 1; rd_en = 0; wdata = $urandom(seed);
            seed = seed + 1;
        end
        // record baseline pop count
        integer pop_start = pop_cnt;
        // stream for 2000 cycles
        for (i = 0; i < 2000; i = i + 1) begin
            @(negedge clk);
            wr_en = 1;
            rd_en = 1;
            wdata = $urandom(seed);
            seed = seed + 1;
        end
        // stop traffic
        @(negedge clk); wr_en = 0; rd_en = 0;
        // compute throughput
        integer pop_end = pop_cnt;
        thr = 100.0 * (pop_end - pop_start) / 2000.0;

        // --------------------------------------------------------------
        // Report results
        // --------------------------------------------------------------
        $display("RESULT data_errors = %0d", data_errors);
        $display("RESULT flag_errors = %0d", flag_errors);
        $display("RESULT throughput_pct = %f", thr);
        $display("RESULT read_latency_cycles = %0d", lat);
        $finish;
    end

    // --------------------------------------------------------------
    // Reference model update (executed on posedge like DUT)
    // --------------------------------------------------------------
    always_ff @(posedge clk) if (rst_n) begin
        // write side of model
        if (wr_en && model_cnt < 32) begin
            model_mem[model_wp % 32] = wdata;
            model_wp = model_wp + 1;
            model_cnt = model_cnt + 1;
        end
        // read side of model
        if (rd_en && model_cnt > 0) begin
            expected_data = model_mem[model_rp % 32];
            model_rp = model_rp + 1;
            model_cnt = model_cnt - 1;
            rd_done = 1;
            pop_cnt = pop_cnt + 1;
        end else begin
            rd_done = 0;
        end
    end

    // --------------------------------------------------------------
    // Checker (executed on negedge after DUT outputs have settled)
    // --------------------------------------------------------------
    always @(negedge clk) if (rst_n) begin
        // flag comparison
        if (full  !== (model_cnt == 32)) flag_errors = flag_errors + 1;
        if (empty !== (model_cnt == 0 )) flag_errors = flag_errors + 1;
        // data comparison
        if (rd_done && rdata !== expected_data) data_errors = data_errors + 1;
    end
endmodule
