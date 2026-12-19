* Low-Power 100MHz Colpitts LC Oscillator with Fast Startup
.param VDD_SCALE=1.0
.temp 27

.model QN NPN (IS=1e-15 BF=150 VAF=100 CJE=0.8p CJC=0.4p TF=15p)

Vdd vdd 0 DC {1.8*VDD_SCALE}

* Base Bias Circuit
Rb1 vdd b 15k
Rb2 b 0 25k
Cb b 0 2n

* Emitter Bias Circuit
Re e 0 510

* Active Transistor
Q1 c b e QN

* Resonator Tank: L=100nH with series ESR and load resistor Rp
Resr vdd vdd_ind 2.0
L1 vdd_ind c 100n
Rp vdd c 620

* Colpitts Capacitive Divider (C1 and C2 in series gives ~25.3pF for 100MHz)
C1 c e 51.0p
C2 e 0 50.0p

* Initial perturbation kick to ensure rapid start-up
Ikick 0 c PULSE(0 1.5m 0 1n 1n 5n 1)

.tran 0.1n 5u

.control
run

meas tran vmax max v(c) from=3.5u to=5.0u
meas tran vmin min v(c) from=3.5u to=5.0u
let vamp_vpp = vmax - vmin

let vmid = (vmax + vmin)/2
let thr = vmid + 0.45*vamp_vpp

meas tran ts when v(c)=$&thr rise=1 td=50n
let startup_us = ts*1e6

meas tran t1 when v(c)=$&vmid rise=300
meas tran t2 when v(c)=$&vmid rise=340
let osc_freq_mhz = 40/(t2 - t1)/1e6

meas tran iavg avg i(Vdd) from=3.5u to=5.0u
meas tran vsup avg v(vdd) from=3.5u to=5.0u
let power_mw = -iavg*vsup*1000

echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT startup_us = $&startup_us"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"

quit
.endc
.end
