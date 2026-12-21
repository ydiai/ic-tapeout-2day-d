* Common-base BJT Colpitts oscillator (~100 MHz): L=100n, C1=C2=49.5p, start-up kick, steady-state measurements
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-15 BF=150 VAF=100 CJE=1p CJC=0.5p TF=20p)
Vdd vdd 0 DC {1.8*VDD_SCALE}
Rb1 vdd b 10k
Rb2 b 0 20k
Cb b 0 1n
Re e 0 500
Q1 c b e QN
L1 vdd c 100n
Rp vdd c 500
C1 c e 49.5p
C2 e 0 49.5p
Ikick 0 c PULSE(0 1m 0 1n 1n 5n 1)
.tran 0.1n 3u
.control
run
meas tran vmax max v(c) from=2u to=3u
meas tran vmin min v(c) from=2u to=3u
let vmid = (vmax + vmin)/2
meas tran t1 when v(c)=1.8 rise=100
meas tran t2 when v(c)=1.8 rise=140
meas tran iavg avg i(Vdd) from=2u to=3u
meas tran vsup avg v(vdd) from=2u to=3u
let vamp_vpp = vmax - vmin
let thr = vmid + 0.4*vamp_vpp/2
meas tran ts when v(c)=$&thr rise=20 td=50n
let osc_freq_mhz = 40/(t2 - t1)/1e6
let startup_us = ts*1e6
let power_mw = -iavg*vsup*1000
echo "RESULT osc_freq_mhz = $&osc_freq_mhz"
echo "RESULT startup_us = $&startup_us"
echo "RESULT vamp_vpp = $&vamp_vpp"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
