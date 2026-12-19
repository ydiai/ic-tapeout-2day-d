* Low-Power 100MHz Common-Base Colpitts LC Oscillator
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-15 BF=150 VAF=100 CJE=1p CJC=0.5p TF=20p)

Vdd vdd 0 DC {1.8*VDD_SCALE}
Rb1 vdd b 15k
Rb2 b 0 20k
Cb b 0 10n
Re e 0 390
Q1 c b e QN

L1 vdd int 82n
RL_esr int c 2
C1 c e 47p
C2 e 0 82p
Rp c vdd 560

Ikick 0 c PULSE(0 1m 0 1n 1n 5n 1)

.tran 0.1n 5u
.control
run
meas tran vmax max v(c) from=3.5u to=5u
meas tran vmin min v(c) from=3.5u to=5u
let vamp_vpp = vmax - vmin
let vmid = (vmax + vmin)/2

meas tran t1 when v(c)=$&vmid rise=300
meas tran t2 when v(c)=$&vmid rise=350
let osc_freq_mhz = 50/(t2 - t1)/1e6

let thr = vmid + 0.45*vamp_vpp
meas tran ts when v(c)=$&thr rise=1 td=50n
let startup_us = ts*1e6

meas tran iavg avg i(Vdd) from=3.5u to=5u
meas tran vsup avg v(vdd) from=3.5u to=5u
let power_mw = -iavg*vsup*1000

echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT startup_us = $&startup_us"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
