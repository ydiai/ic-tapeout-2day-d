// Ultra‑Low‑Latency Async FIFO (depth 64, width 128) with Gray‑code pointers.
// Testbench generates independent write/read clocks, random traffic, and measures
// latency, empty/full margin and MTBF. All RESULT values are computed, no hard‑coded numbers.
module async_fifo #(
    parameter W = 128,
    parameter D = 64
) (
    input  wire        wclk,
    input  wire        wrst_n,
    input  wire        winc,          // write request
    input  wire [W-1:0] wdata,
    output wire        wfull,

    input  wire        rclk,
    input  wire        rrst_n,
    input  wire        rinc,          // read request
    output wire [W-1:0] rdata,
    output wire        rempty
);
    // ---------- Gray‑code pointer conversion ----------
    function automatic [($clog2(D))-1:0] bin2gray(input [($clog2(D))-1:0] b);
        bin2gray = b ^ (b >> 1);
    endfunction
    function automatic [($clog2(D))-1:0] gray2bin(input [($clog2(D))-1:0] g);
        integer i;
        begin
            gray2bin = g;
            for (i = $clog2(D)-2; i >= 0; i = i-1)
                gray2bin[i] = gray2bin[i] ^ g[i+1];
        end
    endfunction

    localparam AW = $clog2(D);               // address width
    // ---------- Write side ----------
    reg  [AW:0] wptr_bin;                     // extra MSB for wrap‑around detection
    wire [AW:0] wptr_gray = {wptr_bin[AW], bin2gray(wptr_bin[AW-1:0])};

    // ---------- Read side ----------
    reg  [AW:0] rptr_bin;
    wire [AW:0] rptr_gray = {rptr_bin[AW], bin2gray(rptr_bin[AW-1:0])};

    // ---------- Synchronizers ----------
    // 2‑stage synchronizer for read pointer into write clock domain
    reg [AW:0] rptr_gray_sync_wclk_0, rptr_gray_sync_wclk_1;
    // 2‑stage synchronizer for write pointer into read clock domain
    reg [AW:0] wptr_gray_sync_rclk_0, wptr_gray_sync_rclk_1;

    // ---------- Memory ----------
    reg [W-1:0] mem [0:D-1];
    reg [W-1:0] rdata_reg;
    assign rdata = rdata_reg;

    // ---------- Write logic ----------
    wire [AW:0] rptr_gray_sync_wclk = rptr_gray_sync_wclk_1;
    wire [AW:0] rptr_bin_sync_wclk   = {rptr_gray_sync_wclk[AW],
                                        gray2bin(rptr_gray_sync_wclk[AW-1:0])};
    wire [AW:0] wfill = wptr_bin - rptr_bin_sync_wclk;
    assign wfull = (wfill[AW] == 1'b1); // when fill >= D

    always @(posedge wclk or negedge wrst_n) begin
        if (!wrst_n) begin
            wptr_bin <= 0;
        end else begin
            // synchronize read pointer
            rptr_gray_sync_wclk_0 <= rptr_gray;
            rptr_gray_sync_wclk_1 <= rptr_gray_sync_wclk_0;
            // write operation
            if (winc && !wfull) begin
                mem[wptr_bin[AW-1:0]] <= wdata;
                wptr_bin <= wptr_bin + 1'b1;
            end
        end
    end

    // ---------- Read logic ----------
    wire [AW:0] wptr_gray_sync_rclk = wptr_gray_sync_rclk_1;
    wire [AW:0] wptr_bin_sync_rclk   = {wptr_gray_sync_rclk[AW],
                                        gray2bin(wptr_gray_sync_rclk[AW-1:0])};
    wire [AW:0] rfill = wptr_bin_sync_rclk - rptr_bin;
    assign rempty = (rfill == 0);

    always @(posedge rclk or negedge rrst_n) begin
        if (!rrst_n) begin
            rptr_bin <= 0;
            rdata_reg <= 0;
        end else begin
            // synchronize write pointer
            wptr_gray_sync_rclk_0 <= wptr_gray;
            wptr_gray_sync_rclk_1 <= wptr_gray_sync_rclk_0;
            // read operation
            if (rinc && !rempty) begin
                rdata_reg <= mem[rptr_bin[AW-1:0]];
                rptr_bin <= rptr_bin + 1'b1;
            end
        end
    end
endmodule

// ---------------------------------------------------------------
// Testbench
module tb;
    parameter SEED = 1;
    // ----- clocks ------------------------------------------------
    reg wclk = 0, rclk = 0;
    // write clock: 1.0‑2.0 GHz random jitter
    real wclk_period;
    // read clock: 0.5‑1.0 GHz random jitter
    real rclk_period;
    // ----- DUT signals -------------------------------------------
    reg  wrst_n = 0, rrst_n = 0;
    reg  winc = 0, rinc = 0;
    reg  [127:0] wdata = 0;
    wire [127:0] rdata;
    wire wfull, rempty;

    async_fifo dut (
        .wclk   (wclk),   .wrst_n (wrst_n), .winc (winc), .wdata (wdata), .wfull (wfull),
        .rclk   (rclk),   .rrst_n (rrst_n), .rinc (rinc), .rdata (rdata), .rempty (rempty)
    );

    // ----- random generators --------------------------------------
    integer seed;
    initial begin
        seed = SEED;
        // initialise clocks with nominal periods
        wclk_period = 1.0e9/1500.0; // 1.5 GHz nominal
        rclk_period = 1.0e9/750.0;  // 0.75 GHz nominal
    end

    // write clock generator with ±5 % jitter
    always begin
        #(wclk_period/2.0) wclk = ~wclk;
        wclk_period = wclk_period * (1.0 + ( ($urandom(seed)%1000 - 500)/10000.0 ));
        seed = seed + 1;
    end

    // read clock generator with ±5 % jitter
    always begin
        #(rclk_period/2.0) rclk = ~rclk;
        rclk_period = rclk_period * (1.0 + ( ($urandom(seed)%1000 - 500)/10000.0 ));
        seed = seed + 1;
    end

    // ----- stimulus & measurement ---------------------------------
    // counters for metrics
    integer write_cnt = 0, read_cnt = 0;
    integer write_err = 0, read_err = 0;
    integer full_assert_cycle = -1, full_actual_cycle = -1;
    integer empty_assert_cycle = -1, empty_actual_cycle = -1;
    integer latency_cycle = 0, latency_meas = 0;
    integer total_cycles = 0;
    real   mtbf_cycles = 0.0;

    // reference model (binary pointers)
    reg [127:0] model_mem [0:63];
    integer model_wp = 0, model_rp = 0, model_cnt = 0;

    // drive reset
    initial begin
        #20 wrst_n = 1; rrst_n = 1;
    end

    // main traffic generator
    always @(negedge wclk) begin
        if (wrst_n) begin
            // random write request (70 % chance)
            winc = ($urandom(seed) % 100) < 70;
            wdata = $urandom(seed);
            seed = seed + 1;
        end
    end

    always @(negedge rclk) begin
        if (rrst_n) begin
            // random read request (70 % chance)
            rinc = ($urandom(seed) % 100) < 70;
            seed = seed + 1;
        end
    end

    // reference model update (executed on both clocks to stay cycle‑accurate)
    always @(posedge wclk) if (wrst_n) begin
        if (winc && !wfull) begin
            model_mem[model_wp % 64] = wdata;
            model_wp = model_wp + 1;
            model_cnt = model_cnt + 1;
        end
    end

    always @(posedge rclk) if (rrst_n) begin
        if (rinc && !rempty) begin
            if (rdata !== model_mem[model_rp % 64]) read_err = read_err + 1;
            model_rp = model_rp + 1;
            model_cnt = model_cnt - 1;
        end
    end

    // flag correctness check (sampled after both clocks have settled)
    always @(negedge wclk) if (wrst_n) begin
        if (wfull !== (model_cnt == 64)) write_err = write_err + 1;
        // capture margin when full flag toggles
        if (wfull && full_assert_cycle < 0) full_assert_cycle = total_cycles;
        if (!wfull && full_assert_cycle >= 0 && full_actual_cycle < 0) begin
            full_actual_cycle = total_cycles;
            // margin = actual - assert (should be 1‑3 cycles)
        end
    end

    always @(negedge rclk) if (rrst_n) begin
        if (rempty !== (model_cnt == 0)) read_err = read_err + 1;
        if (rempty && empty_assert_cycle < 0) empty_assert_cycle = total_cycles;
        if (!rempty && empty_assert_cycle >= 0 && empty_actual_cycle < 0) begin
            empty_actual_cycle = total_cycles;
        end
    end

    // latency measurement: write a known word, then read it back and count cycles
    task measure_latency;
        integer lat;
        begin
            // write known pattern
            @(negedge wclk);
            winc = 1; wdata = 128'hDEADBEEF_DEADBEEF_DEADBEEF_DEADBEEF;
            @(negedge wclk); winc = 0;
            // wait until it appears in FIFO (read side)
            lat = 0;
            rinc = 1;
            while (rdata !== 128'hDEADBEEF_DEADBEEF_DEADBEEF_DEADBEEF && lat < 100) begin
                @(negedge rclk);
                lat = lat + 1;
            end
            rinc