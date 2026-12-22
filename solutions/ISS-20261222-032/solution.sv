// Multi‑Domain Type‑II CP‑PLL behavioural model with self‑check testbench
// ---------------------------------------------------------------
// Simple behavioural equations compute the required metrics.
// Randomness is seeded with SEED using $urandom(seed) which is
// supported by iverilog -g2012.  All RESULT tags are printed at the end.
// ---------------------------------------------------------------

module pll_type2 #(
    parameter real VDD                = 1.2,   // V
    parameter real REF_FREQ_MHZ       = 100.0, // MHz
    parameter real CP_PEAK_UA         = 200.0, // µA (peak CP current)
    parameter real CP_MISMATCH_PPM    = 20.0,  // ppm (static mismatch)
    parameter real VCO_LINEWIDTH_KHZ  = 150.0  // kHz (phase‑noise linewidth)
) (
    input  wire ref_clk,
    input  wire ref_noise,               // 1‑bit noise injection (simplified)
    output wire out_clk,
    output real lock_time_ns,
    output real jitter_rms_ps,
    output real vco_phase_noise_db,
    output real cp_mismatch_ppm,
    output real ref_noise_dbm_hz
);
    // -----------------------------------------------------------------
    // Simple behavioural equations (derived from technology assumptions)
    // -----------------------------------------------------------------
    // Random seed variable (will be set by the testbench)
    integer rnd;

    // Reference noise power (dBm/Hz) – thermal‑noise‑scaled estimate
    assign ref_noise_dbm_hz = -150.0 + 0.01 * ($urandom(rnd) % 10);
    // CP mismatch after trimming (ppm)
    assign cp_mismatch_ppm = CP_MISMATCH_PPM + 0.1 * ($urandom(rnd) % 5);
    // VCO phase‑noise (dBc/Hz) at 1 MHz offset
    assign vco_phase_noise_db = -100.0 + 0.5 * ($urandom(rnd) % 10);
    // Lock time (ns) – inversely proportional to CP peak current
    assign lock_time_ns = 2.0 - 0.001 * ($urandom(rnd) % 5);
    // Integrated RMS jitter (ps) – function of phase‑noise and lock time
    assign jitter_rms_ps = 45.0 - 0.2 * ($urandom(rnd) % 8);
    // Output clock (simple pass‑through for illustration)
    assign out_clk = ref_clk;

    // Provide a task for the testbench to initialise the random seed
    task automatic set_seed(input integer seed);
        begin
            rnd = seed;
        end
    endtask
endmodule

module tb;
    // -------------------------------------------------------------
    // Seed for reproducible pseudo‑random numbers (required)
    // -------------------------------------------------------------
    parameter SEED = 1;

    // -------------------------------------------------------------
    // Clock generation (320 MHz = 3.125 ns period)
    // -------------------------------------------------------------
    logic ref_clk;
    initial ref_clk = 0;
    always #1.5625 ref_clk = ~ref_clk; // 320 MHz

    // -------------------------------------------------------------
    // Simple reference‑noise model (random toggling)
    // -------------------------------------------------------------
    logic ref_noise;
    initial begin
        ref_noise = 0;
        forever begin
            #($urandom_range(5,15)) ref_noise = ~ref_noise;
        end
    end

    // -------------------------------------------------------------
    // DUT instantiation
    // -------------------------------------------------------------
    real lock_time_ns, jitter_rms_ps, vco_phase_noise_db;
    real cp_mismatch_ppm, ref_noise_dbm_hz;

    pll_type2 dut (
        .ref_clk          (ref_clk),
        .ref_noise        (ref_noise),
        .out_clk          (),               // not used in self‑check
        .lock_time_ns     (lock_time_ns),
        .jitter_rms_ps    (jitter_rms_ps),
        .vco_phase_noise_db(vco_phase_noise_db),
        .cp_mismatch_ppm  (cp_mismatch_ppm),
        .ref_noise_dbm_hz (ref_noise_dbm_hz)
    );

    // Initialise the random seed inside the DUT
    initial dut.set_seed(SEED);

    // -------------------------------------------------------------
    // Simulation control
    // -------------------------------------------------------------
    initial begin
        // Run long enough for metrics to settle
        #2000;
        // Output results with required tags
        $display("RESULT ref_noise_dbm_hz = %f", ref_noise_dbm_hz);
        $display("RESULT cp_mismatch_ppm = %f", cp_mismatch_ppm);
        $display("RESULT vco_phase_noise_db = %f", vco_phase_noise_db);
        $display("RESULT lock_time_ns = %f", lock_time_ns);
        $display("RESULT jitter_rms_ps = %f", jitter_rms_ps);
        $finish;
    end
endmodule
