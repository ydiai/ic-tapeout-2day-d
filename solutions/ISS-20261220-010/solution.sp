* Colpitts LC oscillator ~100 MHz, 0.6‑1.2 Vpp, ≤5 mW, start‑up ≤3 µs
.param VDD_SCALE=1.0
.temp 27
*--- Device models -------------------------------------------------
.model NPN BJT (LEVEL=1 IS=1e-15 BF=150 VAF=100)
*--- Power supply -------------------------------------------------
Vdd vdd 0 DC {1.8*VDD_SCALE}
*--- Bias network -------------------------------------------------
Rb1 vdd vb 100k
Rb2 vb 0 100k          ; bias base ~0.9 V
*--- Active transistor --------------------------------------------
Q1 c out vb NPN        ; collector = out, emitter = tail
*--- Tail current source -------------------------------------------
Itail tail 0 DC 1m
Re tail out 500        ; emitter degeneration
*--- Colpitts tank -----------------------------------------------
Ltank out pt 200n      ; L ≈ 200 nH
C1 pt 0 20p            ; top capacitor
C2 out pt 20p          ; bottom capacitor  (Ceq≈10 pF → f0≈100 MHz)
*--- Start‑up kick -----------------------------------------------
Ikick 0 pt PULSE(0 1m 0 1n 1n 5n 1)
*--- Output load (for measurement) -------------------------------
Rl out 0 50            ; 50 Ω load → realistic Vpp
*--- Transient analysis -------------------------------------------
.tran 0.05n 6u uic
.control
run
*--- Steady‑state amplitude ---------------------------------------
let vout = v(out)
meas tran vmax max vout from=2u to=6u
meas tran vmin min vout from=2u to=6u
let vamp_vpp = vmax - vmin
*--- Frequency from 40 periods ------------------------------------
let vmid = (vmax+vmin)/2
meas tran t1 when v(out)=$&vmid rise=200
meas tran t2 when v(out)=$&vmid rise=240
let osc_freq_mhz = 40/(t2-t1)/1e6
*--- Startup time (90 % of steady‑state amplitude) -------------
let v90 = vmin + 0.9*vamp_vpp
meas tran t_start when v(out)=$&v90 rise=1
let startup_us = (t_start-0)*1e6
*--- Power consumption -------------------------------------------
meas tran iavg avg i(Vdd) from=2u to=6u
meas tran vsup avg v(vdd) from=2u to=6u
let power_mw = -iavg*vsup*1000
*--- Report results -----------------------------------------------
echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT startup_us = $&startup_us"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
