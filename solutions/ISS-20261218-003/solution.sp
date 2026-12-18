* Colpitts LC Oscillator 100MHz @ 1.8V, startup <3us, power <5mW
.param VDD_SCALE=1.0
.temp 27

* Power supply
Vdd vdd 0 DC {1.8*VDD_SCALE}
* Bias network (unique resistor names)
Rbias1 vdd vbias 10k
Rbias2 vbias 0 10k

* Active transistor (Level‑1 NMOS)
M1 out vbias 0 0 nmos L=0.18u W=10u

* Colpitts tank
L1 out n1 1uH
C1 n1 n2 10pF
C2 n2 0 10pF
* Differential load for measurement (unique names)
RLp out 0 1k
RLn out 0 1k

* Start‑up kick (short pulse)
Ikick 0 n1 PULSE(0 1m 0 1n 1n 5n 1)

* AC analysis for frequency & peaking
.ac dec 100 10 1Meg
.meas ac g0 find vdb(out) at=100e6
let tgt = g0 - 3.0103
.meas ac f3db when vdb(out)=$&tgt cross=last
.meas ac pk max vdb(out) from=10 to=10k
let peaking_db = pk - g0
.echo "RESULT peaking_db = $&peaking_db"

* Transient analysis for startup, amplitude, power
.tran 0 10u 0 10n uic
.meas tran vmax max v(out) from=2u to=10u
.meas tran vmin min v(out) from=2u to=10u
.meas tran vavg avg v(out) from=2u to=10u
let vamp_vpp = vmax - vmin
.echo "RESULT vamp_vpp = $&vamp_vpp"
.meas tran iavg avg i(Vdd) from=2u to=10u
let power_mw = -iavg*1.8*1000
.echo "RESULT power_mw = $&power_mw"
* Startup time (90% of steady‑state amplitude)
let thr = vavg + 0.9*(vmax - vavg)
.meas tran t_start when v(out)=$&thr rise=1
let startup_us = t_start*1e6
.echo "RESULT startup_us = $&startup_us"
* Oscillation period from zero‑crossings (use 100 cycles)
.meas tran t1 when v(out)=vavg rise=800
.meas tran t2 when v(out)=vavg rise=900
let osc_freq_mhz = 100/(t2-t1)/1e6
.echo "RESULT osc_freq_mhz = $&osc_freq_mhz"

.control
run
quit
.endc
.end
