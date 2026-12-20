// Synchronous FWFT FIFO and comprehensive verification testbench
module sync_fifo_fwft #(
    parameter W = 16,
    parameter D = 16
)(
    input  logic         clk,
    input  logic         rst_n,
    input  logic         wr_en,
    input  logic [W-1:0] wdata,
    input  logic         rd_en,
    output logic [W-1:0] rdata,
    output logic         full,
    output logic         empty
);
    localparam AW = $clog2(D);

    // Storage array implemented with flip-flops for zero-cycle read access (FWFT)
    logic [W-1:0] mem [0:D-1];
    logic [AW-1:0] wptr;
    logic [AW-1:0] rptr;
    logic [AW:0]   count;

    // External interface flags
    assign full  = (count == D);
    assign empty = (count == 0);

    // FWFT asynchronous read port from register file
    assign rdata = mem[rptr];

    wire push = wr_en && !full;
    wire pop  = rd_en && !empty;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wptr  <= '0;
            rptr  <= '0;
            count <= '0;
        end else begin
            if (push) begin
                mem[wptr] <= wdata;
                wptr <= (wptr == D - 1) ? '0 : (wptr + 1'b1);
            end
            if (pop) begin
                rptr <= (rptr == D - 1) ? '0 : (rptr + 1'b1);
            end

            case ({push, pop})
                2'b10: count <= count + 1'b1;
                2'b01: count <= count - 1'b1;
                default: count <= count;
            endcase
        end
    end
endmodule

module tb;
    parameter SEED = 1;
    localparam W = 16;
    localparam D = 16;

    logic         clk;
    logic         rst_n;
    logic         wr_en;
    logic [W-1:0] wdata;
    logic         rd_en;
    wire  [W-1:0] rdata;
    wire          full;
    wire          empty;

    sync_fifo_fwft #(.W(W), .D(D)) dut (
        .clk(clk),
        .rst_n(rst_n),
        .wr_en(wr_en),
        .wdata(wdata),
        .rd_en(rd_en),
        .rdata(rdata),
        .full(full),
        .empty(empty)
    );

    always #5 clk = ~clk;

    // Cycle-accurate reference model
    logic [W-1:0] golden_mem [0:32767];
    integer q_head = 0;
    integer q_tail = 0;
    integer q_count = 0;

    integer data_errors = 0;
    integer flag_errors = 0;
    real    throughput_pct = 0.0;
    integer read_latency_cycles = 0;

    integer i, seed;
    integer b2b_transfers = 0;
    integer lat_cnt;

    // Synchronous monitoring of DUT outputs
    always @(negedge clk) begin
        if (rst_n) begin
            // Check flags consistency
            if (full !== (q_count == D)) begin
                flag_errors = flag_errors + 1;
            end
            if (empty !== (q_count == 0)) begin
                flag_errors = flag_errors + 1;
            end
            // Check FWFT data validity
            if (!empty && (q_count > 0)) begin
                if (rdata !== golden_mem[q_head]) begin
                    data_errors = data_errors + 1;
                end
            end
        end
    end

    // Reference model update on posedge
    always @(posedge clk) begin
        if (rst_n) begin
            if (wr_en && !full) begin
                golden_mem[q_tail] = wdata;
                q_tail = q_tail + 1;
                q_count = q_count + 1;
            end
            if (rd_en && !empty) begin
                q_head = q_head + 1;
                q_count = q_count - 1;
            end
        end
    end

    initial begin
        clk   = 0;
        rst_n = 0;
        wr_en = 0;
        rd_en = 0;
        wdata = '0;
        seed  = SEED;

        #25 rst_n = 1;

        // Test 1: Measure FWFT read latency (cycles from write to data ready at output)
        @(negedge clk);
        wr_en = 1'b1;
        wdata = 16'hCAFE;
        @(negedge clk);
        wr_en = 1'b0;
        lat_cnt = 0;
        while (empty && lat_cnt < 5) begin
            lat_cnt = lat_cnt + 1;
            @(negedge clk);
        end
        read_latency_cycles = lat_cnt;
        // Pop the test word
        rd_en = 1'b1;
        @(negedge clk);
        rd_en = 1'b0;

        // Drain remainder
        while (!empty) begin
            @(negedge clk);
            rd_en = 1'b1;
        end
        @(negedge clk);
        rd_en = 1'b0;

        // Test 2: 10,000 cycles of mixed random backpressure traffic
        for (i = 0; i < 10000; i = i + 1) begin
            @(negedge clk);
            wr_en = ($urandom(seed) % 100) < ((i / 1500) % 2 ? 40 : 80);
            rd_en = ($urandom(seed) % 100) < ((i / 1500) % 2 ? 80 : 40);
            wdata = $urandom(seed) & 16'hFFFF;
            seed  = seed + 1;
        end

        // Drain buffer cleanly
        @(negedge clk);
        wr_en = 0;
        rd_en = 1;
        repeat (D + 4) @(negedge clk);
        rd_en = 0;

        // Test 3: 2000 cycles back-to-back continuous throughput stress test
        // Pre-fill to half capacity
        for (i = 0; i < (D / 2); i = i + 1) begin
            @(negedge clk);
            wr_en = 1'b1;
            rd_en = 1'b0;
            wdata = $urandom(seed) & 16'hFFFF;
            seed  = seed + 1;
        end

        b2b_transfers = 0;
        for (i = 0; i < 2000; i = i + 1) begin
            @(negedge clk);
            wr_en = 1'b1;
            rd_en = 1'b1;
            wdata = $urandom(seed) & 16'hFFFF;
            seed  = seed + 1;
            if (!empty && !full) begin
                b2b_transfers = b2b_transfers + 1;
            end
        end

        @(negedge clk);
        wr_en = 0;
        rd_en = 0;
        repeat (10) @(negedge clk);

        throughput_pct = (b2b_transfers * 100.0) / 2000.0;

        $display("RESULT data_errors = %0d", data_errors);
        $display("RESULT flag_errors = %0d", flag_errors);
        $display("RESULT throughput_pct = %f", throughput_pct);
        $display("RESULT read_latency_cycles = %0d", read_latency_cycles);
        $finish;
    end
endmodule
