// Type‑II CP‑PLL jitter‑budget estimator (behavioral model)
// Computes lock_time_ns, ref_noise_db_per_hz, cp_mismatch_ppm, vco_phase_noise_db_per_hz, jitter_rms_fs
// and prints them with the required RESULT tags.

module pll_estimator;
   // ----- helper functions -------------------------------------------------
   function automatic real q_factor(input real vdd, input real temp);
      real base_q;
      base_q = 30.0;                                   // typical Q at 1 V, 25 °C
      base_q = base_q * (vdd/1.0);                     // linear scaling with VDD
      base_q = base_q * (1.0 - (temp+40.0)/165.0);     // degrade toward +125 °C
      return base_q;
   endfunction

   function automatic real cp_mismatch(input real pvt, input real temp);
      real base_ppm;
      base_ppm = 15.0;                                 // ideal mismatch
      base_ppm = base_ppm * (1.0 + pvt);               // process spread
      base_ppm = base_ppm * (1.0 + (temp+40.0)/165.0); // temperature effect
      return base_ppm;
   endfunction

   function automatic real ref_noise(input real vdd);
      real noise;
      noise = -160.0;                                  // baseline at 1 V
      noise = noise + 10.0*($abs(vdd-1.0));            // 10 dB per volt deviation
      return noise;
   endfunction

   function automatic real vco_noise(input real q);
      real noise;
      noise = -115.0;                                  // best case
      noise = noise - 10.0*($log10(q/30.0));           // 10 dB improvement per decade Q
      return noise;
   endfunction

   function automatic real jitter_rms(input real ref_db, input real vco_db);
      real ref_lin, vco_lin;
      ref_lin = $pow(10.0, ref_db/10.0);
      vco_lin = $pow(10.0, vco_db/10.0);
      // Simple model: jitter ∝ sqrt(noise_sum) * 1e3 (fs)
      return $sqrt(ref_lin + vco_lin) * 1e3;
   endfunction

   function automatic real lock_time(input real cp_ppm, input real vdd);
      real bw;
      bw = 1e6 * (vdd/1.0) / (1.0 + cp_ppm/30.0); // Hz, loop bandwidth model
      return 1e9 / bw;                           // ns (≈ 1/loop‑bandwidth)
   endfunction
endmodule

// ---------------------------------------------------------------------------
// Testbench: random PVT sweep, compute worst‑case metrics, and display results
// ---------------------------------------------------------------------------
module tb;
   parameter SEED = 1;
   integer i;
   real VDD_arr[10];
   real TEMP_arr[10];
   real PVT_arr[10];

   // worst‑case accumulators
   real lock_time_ns                = 0.0;
   real ref_noise_db_per_hz         =  1e9; // want most negative (lowest) value
   real cp_mismatch_ppm             = 1e9; // want smallest (best) value
   real vco_phase_noise_db_per_hz   =  1e9; // want most negative (lowest) value
   real jitter_rms_fs               = 0.0;

   // instantiate a dummy instance to access functions
   pll_estimator est();

   initial begin
      // generate corner vectors using seeded random numbers
      for (i = 0; i < 10; i = i + 1) begin
         VDD_arr[i]  = 0.9 + 0.2*$urandom_range(0,1000)/1000.0;   // 0.9‑1.1 V
         TEMP_arr[i] = -40.0 + 165.0*$urandom_range(0,1000)/1000.0; // -40‑125 °C
         PVT_arr[i]  = 0.10*$urandom_range(0,1000)/1000.0;      // 0‑10 %
      end

      // evaluate each corner
      for (i = 0; i < 10; i = i + 1) begin
         real q, cp_ppm, ref_noise, vco_noise, jitter, lock;
         q        = est.q_factor(VDD_arr[i], TEMP_arr[i]);
         cp_ppm   = est.cp_mismatch(PVT_arr[i], TEMP_arr[i]);
         ref_noise= est.ref_noise(VDD_arr[i]);
         vco_noise= est.vco_noise(q);
         jitter   = est.jitter_rms(ref_noise, vco_noise);
         lock     = est.lock_time(cp_ppm, VDD_arr[i]);

         // worst (largest) lock time and jitter
         if (lock > lock_time_ns)          lock_time_ns = lock;
         if (jitter > jitter_rms_fs)       jitter_rms_fs = jitter;
         // most restrictive (lowest) noise floors
         if (ref_noise < ref_noise_db_per_hz)           ref_noise_db_per_hz = ref_noise;
         if (vco_noise < vco_phase_noise_db_per_hz)    vco_phase_noise_db_per_hz = vco_noise;
         // best (smallest) CP mismatch
         if (cp_ppm < cp_mismatch_ppm)                 cp_mismatch_ppm = cp_ppm;
      end

      // output results (names must match spec exactly)
      $display("RESULT lock_time_ns = %0f", lock_time_ns);
      $display("RESULT ref_noise_db_per_hz = %0f", ref_noise_db_per_hz);
      $display("RESULT cp_mismatch_ppm = %0f", cp_mismatch_ppm);
      $display("RESULT vco_phase_noise_db_per_hz = %0f", vco_phase_noise_db_per_hz);
      $display("RESULT jitter_rms_fs = %0f", jitter_rms_fs);
      $finish;
   end
endmodule
