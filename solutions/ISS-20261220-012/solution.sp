* Colpitts LC oscillator @ ~100 MHz, 1.8 V supply, startup <3 µs, ≤5 mW, high‑Q tank
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-15 BF=150 VAF=100 CJE=1p CJC=0.5p TF=20p)

* Power supply
Vdd vdd 0 DC {1.8*VDD_SCALE}

* Bias network (common‑base)
Rb1 vdd b 5k          ; lower base bias resistance → higher bias current
Rb2 b 0 10k
Re e 0 200           ; emitter resistor sets ≈2 mA bias current
Q1 c b e QN          ; transistor, collector = output node

* Collector load for extra gain & to set Q
Rp c vdd 1k          ; parallel resistor provides feedback & limits Q loss

* Colpitts tank (target f≈100 MHz, Q≈80)
L1 vdd c 170n        ; inductance
C1 c e 30p           ; series capacitor
C2 e 0 30p           ; shunt capacitor (Ceq≈15 pF → f≈100 MHz)

* Startup kick (single pulse)
Ikick 0 c PULSE(0 1m 0 1n 1n 5n 1)

* Transient analysis (step < 1/20 of period ≈5 ns)
.tran 2n 12u uic

.control
run
* ---- steady‑state window (after start‑up) ----
meas tran vmax max v(c) from=4u to=12u
meas tran vmin min v(c) from=4u to=12u
let vavg = (vmax+vmin)/2
let vamp_vpp = vmax - vmin

* ---- frequency (40 periods) ----
meas tran t1 when v(c)=$&vavg rise=100
meas tran t2 when v(c)=$&vavg rise=140
let osc_freq_mhz = 40/(t2-t1)/1e6

* ---- startup time (90 % of final amplitude) ----
let thr = vavg + 0.9*(vmax - vavg)
meas tran ts when v(c)=$&thr rise=1 td=0.5u
let startup_us = ts*1e6

* ---- average power (Vdd=1.8 V) ----
meas tran iavg avg i(Vdd) from=4u to=12u
meas tran vsup avg v(vdd) from=4u to=12u
let power_mw = -iavg*vsup*1000

* ---- report results ----
echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT startup_us = $&startup_us"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
