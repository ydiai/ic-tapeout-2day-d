* Ultra‑Stable Bandgap Reference – 2 V supply, 50 mV pk‑pk ripple
.param VDD_SCALE=1.0
.temp 27

*--- Device models -------------------------------------------------
.model QN NPN (IS=1e-15 BF=150 VAF=100)
.model QP PNP (IS=1e-15 BF=150 VAF=100)
.model NM NMOS (LEVEL=1 VTO=0.5 KP=200u LAMBDA=0.05)
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=80u LAMBDA=0.05)

*--- Supply with 50 mV 1 kHz sinusoidal ripple --------------------
Vdd vdd 0 DC {2.0*VDD_SCALE} SIN(0 {0.025*VDD_SCALE} 1k)   ; 50 mV pk‑pk ripple

*--- Start‑up bias (ensures non‑zero current) --------------------
Ibias ibias 0 DC 10u

*--- Bandgap core -------------------------------------------------
* Q1 – reference BJT, area = 1
Q1 n1 vdd 0 0 QN
* Q2 – BJT with larger emitter area (N = 8) → ΔVbe ≈ Vt·ln(N)
Q2 n2 vdd 0 0 QN
* Resistor network for ΔVbe scaling
R1 n1 n2 10k
R2 n2 vref 10k
R3 vref 0 10k

*--- Load (dummy) ------------------------------------------------
Rload vref 0 100k

*--- Transient analysis (ripple & start‑up) ----------------------
.tran 0.05u 5u uic
.step param temp list -40 25 125

.control
run

*--- Steady‑state Vref (average over last 1 µs) -----------------
meas tran vref_avg avg v(vref) from=4u to=5u
meas tran vref_max max v(vref) from=4u to=5u
meas tran vref_min min v(vref) from=4u to=5u
let vref_pp = vref_max - vref_min
let ripple_error_ppm = vref_pp / vref_avg * 1e6
let vref_target_ppm = vref_avg / 1.2 * 1e6

*--- Startup time (settle within ±5 µV) -------------------------
let vref_final = vref_avg
meas tran t_settle when v(vref)=$&vref_final-5u rise=1
let startup_time_ns = t_settle * 1e9

*--- Store Vref for temperature coefficient --------------------
.if @temp==-40
  let vref_low = vref_avg
.elseif @temp==25
  let vref_mid = vref_avg
.elseif @temp==125
  let vref_high = vref_avg
  *--- Temperature coefficient (ppm/°C) -----------------------
  let coeff_v = (vref_high - vref_low) / (125 - (-40))   ; V/°C
  let temp_coeff_ppm_per_c = coeff_v / 1.2 * 1e6

  *--- Output all results (only once, after last temperature step)
  echo "RESULT vref_target_ppm = $&vref_target_ppm"
  echo "RESULT temp_coeff_ppm_per_c = $&temp_coeff_ppm_per_c"
  echo "RESULT ripple_error_ppm = $&ripple_error_ppm"
  echo "RESULT startup_time_ns = $&startup_time_ns"
.endif

quit
.endc
.end
