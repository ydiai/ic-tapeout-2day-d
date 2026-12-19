* Cross-coupled NMOS LC oscillator (~200 MHz): start-up kick, steady-state frequency/amplitude/power
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.5 KP=400u LAMBDA=0.05 CGSO=0.3n CGDO=0.3n)
Vdd vdd 0 DC {1.8*VDD_SCALE}
L1 vdd p 100n
L2 vdd n 100n
Rp1 vdd p 1k
Rp2 vdd n 1k
C1 p n 3.2p
M1 p n t 0 NM W=200u L=0.35u
M2 n p t 0 NM W=200u L=0.35u
Itail t 0 DC 1m
Ikick 0 p PULSE(0 1m 0 1n 1n 5n 1)
.ic v(p)=1.8 v(n)=1.7
.tran 0.1n 2u uic
.control
run
let vd = v(p) - v(n)
meas tran vmax max vd from=1.5u to=2u
meas tran vmin min vd from=1.5u to=2u
meas tran t1 when vd=0 rise=300
meas tran t2 when vd=0 rise=340
meas tran iavg avg i(Vdd) from=1.5u to=2u
meas tran vsup avg v(vdd) from=1.5u to=2u
let vamp_vpp = vmax - vmin
let osc_freq_mhz = 40/(t2 - t1)/1e6
let power_mw = -iavg*vsup*1000
echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
