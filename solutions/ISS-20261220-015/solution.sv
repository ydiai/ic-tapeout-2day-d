// Synchronous FIFO (depth 16, width 32) with registered read data (1‑cycle latency)
// Testbench generates random back‑pressure, measures data/flag errors, throughput and read latency.
module fifo #(parameter W = 32, parameter D = 16) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        wr_en,
    input  wire [W-1:0] wdata,
    input  wire        rd_en,
    output reg  [W-1:0] rdata,
    output wire        full,
    output wire        empty
);
    // address width = ceil(log2(D))
    localparam AW = $clog2(D);
    // memory array
    reg [W-1:0] mem [0:D-1];
    // write/read pointers with one extra bit for full/empty detection
    reg [AW:0] wptr, rptr;
    // fill level (wrap‑around safe)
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
    // -------------------------------------------------------------------------
    // Parameters & seeds
    // -------------------------------------------------------------------------
    parameter SEED = 1;
    integer seed;

    // -------------------------------------------------------------------------
    // DUT interface
    // -------------------------------------------------------------------------
    reg          clk = 0;
    reg          rst_n = 0;
    reg          wr_en = 0;
    reg          rd_en = 0;
    reg  [31:0]  wdata = 0;
    wire [31:0]  rdata;
    wire         full, empty;

    fifo #(.W(32), .D(16)) dut (
        .clk   (clk),
        .rst_n (rst_n),
        .wr_en (wr_en),
        .wdata (wdata),
        .rd_en (rd_en),
        .rdata (rdata),
        .full  (full),
        .empty (empty)
    );

    // clock: 2 GHz → 0.5 ns period
    always #0.25 clk = ~clk;

    // -------------------------------------------------------------------------
    // Reference model (cycle‑accurate)
    // -------------------------------------------------------------------------
    reg [31:0] model_mem [0:15];
    integer    model_wp = 0, model_rp = 0;
    integer    model_cnt = 0;   // number of valid entries
    integer    pops = 0;        // successful reads

    // drive inputs on negedge, model consumes on posedge (avoid race)
    always @(negedge clk) begin
        // random traffic generator (phase 1)
        if (rst_n && $time < 200_000) begin
            wr_en = ($urandom(seed) % 100) < 70;   // 70 % write probability
            rd_en = ($urandom(seed) % 100) < 70;   // 70 % read probability
            wdata = $urandom(seed);
            seed = seed + 1;
        end
    end

    // model update on posedge
    reg do_wr, do_rd, last_pop;
    always @(posedge clk) if (rst_n) begin
        // determine legal ops based on model count
        do_wr = wr_en && (model_cnt < 16);
        do_rd = rd_en && (model_cnt > 0);
        last_pop = do_rd;
        // write
        if (do_wr) begin
            model_mem[model_wp] = wdata;
            model_wp = (model_wp + 1) % 16;
        end
        // read
        if (do_rd) begin
            // expected data will be checked later
            model_rp = (model_rp + 1) % 16;
            pops = pops + 1;
        end
        model_cnt = model_cnt + do_wr - do_rd;
    end

    // -------------------------------------------------------------------------
    // Checker (evaluated on negedge after DUT registers settle)
    // -------------------------------------------------------------------------
    integer data_errors = 0;
    integer flag_errors = 0;
    reg [31:0] expected_data;
    always @(negedge clk) if (rst_n) begin
        // flag verification
        if (full  !== (model_cnt == 16)) flag_errors = flag_errors + 1;
        if (empty !== (model_cnt == 0 )) flag_errors = flag_errors + 1;
        // data verification (only when a read actually occurred)
        if (last_pop) begin
            expected_data = model_mem[(model_rp + 15) % 16]; // data that should appear on rdata
            if (rdata !== expected_data) data_errors = data_errors + 1;
        end
    end

    // -------------------------------------------------------------------------
    // Measurement variables
    // -------------------------------------------------------------------------
    integer latency_cnt;
    integer latency_meas;   // measured latency (cycles)
    integer steady_start, steady_end;
    integer steady_pops0, steady_pops1;
    real    throughput_pct;

    // -------------------------------------------------------------------------
    // Test sequence
    // -------------------------------------------------------------------------
    initial begin
        seed = SEED;
        // reset
        #1.5 rst_n = 1;
        // -----------------------------------------------------------------
        // Phase 1 : random back‑pressure traffic (fills/drains many times)
        // -----------------------------------------------------------------
        repeat (100_000) @(negedge clk);
        // -----------------------------------------------------------------
        // Phase 2 : measure read latency (single word)
        // -----------------------------------------------------------------
        // write a known word
        @(negedge clk); wr_en = 1; wdata = 32'hA5A5A5A5;
        @(negedge clk); wr_en = 0;
        // issue read request
        @(negedge clk); rd_en = 1; latency_cnt = 0;
        // wait until data appears
        while (rdata !== 32'hA5A5A5A5 && latency_cnt < 10) begin
            @(negedge clk); rd_en = 0; latency_cnt = latency_cnt + 1;
        end
        latency_meas = latency_cnt;
        rd_en = 0;
        // -----------------------------------------------------------------
        // Phase 3 : sustained streaming to evaluate throughput
        // -----------------------------------------------------------------
        // fill FIFO to half‑full then stream read+write each cycle
        // (ensure steady state)
        // pre‑fill
        repeat (8) @(negedge clk) begin wr_en = 1; wdata = $urandom(seed); seed = seed + 1; end
        // start measurement
        @(negedge clk);
        steady_start = $time;
        steady_pops0 = pops;
        repeat (2000) @(negedge clk) begin wr_en = 1; rd_en = 1; wdata = $urandom(seed); seed = seed + 1; end
        @(negedge clk);
        steady_end = $time;
        steady_pops1 = pops;
        // compute throughput (% of cycles where a read succeeded)
        throughput_pct = 100.0 * (steady_pops1 - steady_pops0) / 2000.0;

        // -----------------------------------------------------------------
        // Report results
        // -----------------------------------------------------------------
        $display("RESULT data_errors = %0d", data_errors);
        $display("RESULT flag_errors = %0d", flag_errors);
        $display("RESULT throughput_pct = %0f", throughput_pct);
        $display("RESULT read_latency_cycles = %0d", latency_meas);
        $finish;
    end
endmodule
