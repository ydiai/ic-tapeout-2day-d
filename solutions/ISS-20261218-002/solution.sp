* Colpitts LC Oscillator for 100 MHz LO @ 1.8 V
.param VDD_SCALE=1.0
.temp 27
* Supply
Vdd vdd 0 DC {1.8*VDD_SCALE}
* Bias transistor (NMOS) – provides negative resistance
M1 out inn vdd 0 nmos_lvt L=0.04u W=2u AD=0.04u AS=0.04u PD=0.16u PS=0.16u
.model nmos_lvt nmos (level=1 Vto=0.45 Kp=120u)
* Cross‑coupled BJT pair (emitter‑coupled)
Q1 out inn 0 bjt_n
Q2 inn out 0 bjt_n
.model bjt_n npn (bf=200 Vaf=100)
* LC tank (Colpitts)
* L1 and C1 form series branch, C2 is shunt to ground
L1 out n1 10nH
C1 n1 n2 2pF
C2 n2 0 2pF
* Load (high‑impedance buffer)
Ebuf out_buf 0 out 0 1
Rload out_buf 0 1k
* Simulation control
.control
  * AC analysis for verification (optional)
  ac dec 100 10 1meg
  let g0 = vdb(out) at=100e6
  let tgt = g0 - 3.0103
  meas ac f3db find vdb(out) when vdb(out)=$&tgt cross=last
  echo "RESULT osc_freq_mhz = $&f3db/1e6"
  * Transient for startup, power and Vpp
  tran 0.1n 15u uic
  * steady‑state Vpp (max‑min) from 10 µs to 15 µs
  meas tran vmax max v(out) from=10u to=15u
  meas tran vmin min v(out) from=10u to=15u
  let vpp = vmax - vmin
  echo "RESULT vamp_vpp = $&vpp"
  * frequency from two successive zero‑crossings after 10 µs
  meas tran t1 when v(out)=0 rise=1 from=10u to=15u
  meas tran t2 when v(out)=0 rise=1 from=t1+0 to=15u
  let period = t2 - t1
  let fmhz = 1/period/1e6
  echo "RESULT osc_freq_mhz = $&fmhz"
  * startup time: when Vpp reaches 90 % of steady‑state value
  let vthr = vmin + 0.9*vpp
  meas tran t_startup when v(out)=vthr rise=1 from=0 to=10u
  let startup_us = t_startup*1e6
  echo "RESULT startup_us = $&startup_us"
  * average power over 10 µs to 15 µs
  meas tran p_avg avg i(Vdd)*v(vdd) from=10u to=15u
  let p_mw = p_avg/1e-3
  echo "RESULT power_mw = $&p_mw"
  quit
.endc
.end
