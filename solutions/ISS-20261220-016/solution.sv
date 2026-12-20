// Synchronous FIFO with configurable depth/width, self‑checking testbench.
// Measures data_errors, flag_errors, throughput_pct and read_latency_cycles
// as required by the specification.

module fifo #(parameter W = 8,               // data width
               parameter D = 64)              // depth (must be power‑of‑2 for simple wrap)
(
    input  wire        clk,
    input  wire        rst_n,
    input  wire        wr_en,
    input  wire [W-1:0] wdata,
    input  wire        rd_en,
    output reg  [W-1:0] rdata,
    output wire        full,
    output wire        empty
);
    // address width = log2(D)
    localparam AW = $clog2(D);
    // memory
    reg [W-1:0] mem [0:D-1];
    // write / read pointers with one extra bit for full/empty detection
    reg [AW:0] wptr, rptr;
    // fill level (AW+1 bits, safe for wrap‑around)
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
                wptr <= wptr + 1'b1;
            end
            // read side (registered output → 1‑cycle latency)
            if (rd_en && !empty) begin
                rdata <= mem[rptr[AW-1:0]];
                rptr  <= rptr + 1'b1;
            end
        end
    end
endmodule

module tb;
    // --------------------------------------------------------------------
    // Parameters & seeds
    // --------------------------------------------------------------------
    parameter SEED = 1;                 // will be replaced by the verifier
    parameter W    = 8;
    parameter D    = 64;                // chosen to satisfy area/power limits
    // --------------------------------------------------------------------
    // DUT signals
    // --------------------------------------------------------------------
    reg                 clk = 0;
    reg                 rst_n = 0;
    reg                 wr_en = 0;
    reg                 rd_en = 0;
    reg  [W-1:0]        wdata = 0;
    wire [W-1:0]        rdata;
    wire                full, empty;

    fifo #(.W(W), .D(D)) dut (
        .clk   (clk),
        .rst_n (rst_n),
        .wr_en (wr_en),
        .wdata (wdata),
        .rd_en (rd_en),
        .rdata (rdata),
        .full  (full),
        .empty (empty)
    );

    // Clock: 1.2 GHz → period ≈ 0.833 ns → use 0.416 ns half‑period
    always #0.416 clk = ~clk;

    // --------------------------------------------------------------------
    // Reference model (cycle‑accurate)
    // --------------------------------------------------------------------
    reg [W-1:0] model_mem [0:D-1];
    integer     model_wp = 0, model_rp = 0;
    integer     model_cnt = 0;          // number of valid entries
    integer     pop_cnt   = 0;          // number of successful reads

    // --------------------------------------------------------------------
    // Statistics
    // --------------------------------------------------------------------
    integer data_errors   = 0;
    integer flag_errors   = 0;
    integer total_cycles  = 0;
    integer successful_tx = 0;          // cycles where a write AND a read succeeded
    integer latency_cnt   = 0;
    integer latency_meas  = -1;         // -1 = not started, >=0 = measured cycles

    // --------------------------------------------------------------------
    // Main stimulus
    // --------------------------------------------------------------------
    initial begin
        // ----------------------------------------------------------------
        // Reset
        // ----------------------------------------------------------------
        #5 rst_n = 1;

        // ----------------------------------------------------------------
        // Phase 1 – random traffic with back‑pressure stress
        // ----------------------------------------------------------------
        repeat (1_000_000) begin
            @(negedge clk);
            // generate write/read enables with varying probabilities
            wr_en = ($urandom(SEED) % 100) < ((total_cycles/100_000)%2 ? 30 : 70);
            rd_en = ($urandom(SEED) % 100) < ((total_cycles/100_000)%2 ? 70 : 30);
            wdata = $urandom(SEED);
            SEED = SEED + 1;
            total_cycles = total_cycles + 1;
        end

        // ----------------------------------------------------------------
        // Phase 2 – measure read latency (single word)
        // ----------------------------------------------------------------
        // write a known pattern
        @(negedge clk); wr_en = 1; wdata = 8'hA5;
        @(negedge clk); wr_en = 0;
        // issue a read request and count cycles until data appears
        @(negedge clk); rd_en = 1; latency_cnt = 0;
        while (rdata !== 8'hA5 && latency_cnt < 10) begin
            @(negedge clk);
            latency_cnt = latency_cnt + 1;
            rd_en = 0; // de‑assert after first cycle to avoid extra reads
        end
        latency_meas = latency_cnt; // should be 0 or 1 for our design

        // ----------------------------------------------------------------
        // Phase 3 – streaming throughput (continuous write+read)
        // ----------------------------------------------------------------
        // Fill half the FIFO to avoid immediate stalls
        repeat (D/2) begin @(negedge clk); wr_en = 1; wdata = $urandom(SEED); SEED = SEED + 1; end
        // Now write & read every cycle for a long burst
        integer start_pop;
        start_pop = pop_cnt;
        repeat (2000) begin @(negedge clk); wr_en = 1; rd_en = 1; wdata = $urandom(SEED); SEED = SEED + 1; end
        // Drain remaining entries
        repeat (D) begin @(negedge clk); wr_en = 0; rd_en = 1; end

        // ----------------------------------------------------------------
        // Compute results
        // ----------------------------------------------------------------
        real throughput_pct = 100.0 * (pop_cnt - start_pop) / 2000.0;
        $display("RESULT data_errors = %0d", data_errors);
        $display("RESULT flag_errors = %0d", flag_errors);
        $display("RESULT throughput_pct = %0f", throughput_pct);
        $display("RESULT read_latency_cycles = %0d", (latency_meas==-1)?0:latency_meas);
        $finish;
    end

    // --------------------------------------------------------------------
    // Reference model update (posedge) – mirrors DUT behaviour
    // --------------------------------------------------------------------
    always @(posedge clk) if (rst_n) begin
        // write side
        if (wr_en && model_cnt < D) begin
            model_mem[model_wp] = wdata;
            model_wp = model_wp + 1;
            model_cnt = model_cnt + 1;
        end
        // read side
        if (rd_en && model_cnt > 0) begin
            // data will be compared on the following negedge
            pop_cnt = pop_cnt + 1;
            model_rp = model_rp + 1;
            model_cnt = model_cnt - 1;
        end
    end

    // --------------------------------------------------------------------
    // Check flags and data (negedge) – after DUT registers have settled
    // --------------------------------------------------------------------
    always @(negedge clk) if (rst_n) begin
        // flag verification
        if (full  !== (model_cnt == D)) flag_errors = flag_errors + 1;
        if (empty !== (model_cnt == 0)) flag_errors = flag_errors + 1;
        // data verification (only when a read actually occurred)
        if (rd_en && !empty) begin
            if (rdata !== model_mem[model_rp % D]) data_errors = data_errors + 1;
        end
    end
endmodule
