// Synchronous FIFO with configurable depth/width, registered read (1‑cycle latency)
// Self‑checking testbench measures data_errors, flag_errors, throughput_pct and read_latency_cycles
module fifo #(parameter W = 8, parameter D = 32) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        wr_en,
    input  logic [W-1:0] wdata,
    input  logic        rd_en,
    output logic [W-1:0] rdata,
    output logic        full,
    output logic        empty
);
    // address width = ceil(log2(D))
    localparam AW = $clog2(D);
    // memory array
    logic [W-1:0] mem [0:D-1];
    // pointers with one extra bit for wrap‑around detection
    logic [AW:0] wptr, rptr;
    // fill level (AW+1 bits) – safe for wrap‑around
    wire [AW:0] fill = wptr - rptr;
    assign full  = (fill == D);
    assign empty = (fill == 0);

    // synchronous write/read, registered output
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wptr <= '0;
            rptr <= '0;
            rdata <= '0;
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
    // -------------------------------------------------------------------------
    // Random seed – change SEED to get different stimulus patterns
    // -------------------------------------------------------------------------
    parameter SEED = 1;
    // -------------------------------------------------------------------------
    // DUT signals
    // -------------------------------------------------------------------------
    logic clk = 0, rst_n = 0;
    logic wr_en = 0, rd_en = 0;
    logic [7:0] wdata = 0;
    wire [7:0] rdata;
    wire full, empty;

    // -------------------------------------------------------------------------
    // Instantiate FIFO (width 8, depth 32 – fits area/power budget)
    // -------------------------------------------------------------------------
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

    // -------------------------------------------------------------------------
    // Clock generation (period = 10 time units → 1.2 GHz ≈ 0.833 ns, scaled)
    // -------------------------------------------------------------------------
    always #5 clk = ~clk;

    // -------------------------------------------------------------------------
    // Reference model (behavioural) – mirrors FIFO semantics
    // -------------------------------------------------------------------------
    logic [7:0] model_mem [0:31];
    integer    wp = 0, rp = 0, cnt = 0;
    integer    data_errors = 0, flag_errors = 0;
    integer    pop_cnt = 0, pop_start = 0;
    real       thr;
    integer    lat = 0;

    // -------------------------------------------------------------------------
    // Drive stimulus (random traffic, back‑pressure, latency, throughput)
    // -------------------------------------------------------------------------
    initial begin
        integer i, seed;
        seed = SEED;
        #22 rst_n = 1;                     // release reset after a few cycles

        // -------------------------------------------------------------
        // Phase 1 – random write/read traffic, includes back‑pressure
        // -------------------------------------------------------------
        for (i = 0; i < 6000; i = i + 1) begin
            @(negedge clk);
            // probability toggles every 1000 cycles to stress both sides
            wr_en = ($urandom(seed) % 100) < ((i/1000)%2 ? 30 : 70);
            rd_en = ($urandom(seed) % 100) < ((i/1000)%2 ? 70 : 30);
            wdata = $urandom(seed);
            seed = seed + 1;
        end

        // -------------------------------------------------------------
        // Phase 2 – measure read latency (single write then read)
        // -------------------------------------------------------------
        @(negedge clk); wr_en = 1; wdata = 8'hA5;
        @(negedge clk); wr_en = 0; rd_en = 1; lat = 0;
        while (rdata !== 8'hA5 && lat < 10) begin
            @(negedge clk);
            rd_en = 0;
            lat = lat + 1;
        end
        rd_en = 0;

        // -------------------------------------------------------------
        // Phase 3 – streaming throughput (write+read every cycle)
        // -------------------------------------------------------------
        // fill half the FIFO first
        repeat (16) @(negedge clk) begin wr_en = 1; rd_en = 0; wdata = $urandom(seed); end
        pop_start = pop_cnt;
        for (i = 0; i < 1000; i = i + 1) begin
            @(negedge clk);
            wr_en = 1;
            rd_en = 1;
            wdata = i[7:0];
        end
        // stop traffic
        @(negedge clk); wr_en = 0; rd_en = 0;

        // -------------------------------------------------------------
        // Compute throughput (% of cycles where a transfer succeeded)
        // -------------------------------------------------------------
        thr = 100.0 * (pop_cnt - pop_start) / 1000.0;

        // -------------------------------------------------------------
        // Report results
        // -------------------------------------------------------------
        $display("RESULT data_errors = %0d", data_errors);
        $display("RESULT flag_errors = %0d", flag_errors);
        $display("RESULT throughput_pct = %f", thr);
        $display("RESULT read_latency_cycles = %0d", lat);
        $finish;
    end

    // -------------------------------------------------------------------------
    // Reference model update (posedge) – mirrors FIFO behaviour
    // -------------------------------------------------------------------------
    always_ff @(posedge clk) if (rst_n) begin
        // write side of model
        if (wr_en && cnt < 32) begin
            model_mem[wp % 32] = wdata;
            wp = wp + 1;
        end
        // read side of model
        if (rd_en && cnt > 0) begin
            // compare data when a pop occurs
            if (rdata !== model_mem[rp % 32]) data_errors = data_errors + 1;
            rp = rp + 1;
            pop_cnt = pop_cnt + 1;
        end
        // update count
        cnt = cnt + (wr_en && cnt < 32) - (rd_en && cnt > 0);
    end

    // -------------------------------------------------------------------------
    // Flag checking (negedge – after DUT registers have settled)
    // -------------------------------------------------------------------------
    always @(negedge clk) if (rst_n) begin
        if (full  !== (cnt == 32)) flag_errors = flag_errors + 1;
        if (empty !== (cnt == 0))  flag_errors = flag_errors + 1;
    end
endmodule
