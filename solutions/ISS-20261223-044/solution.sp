* Wide-Range LC-Tank VCO with Amplitude Stabilization (28 GHz class, 0.9 V, 22 nm bulk CMOS level-1)
.param VDD_SCALE=1.0
.temp 27
.options gmin=1e-10 reltol=1e-3 itl4=100
.model NM NMOS (LEVEL=1 VTO=0.35 KP=300u LAMBDA=0.04 CGSO=0.15n CGDO=0.15n)
.model PM PMOS (LEVEL=1 VTO=-0.35 KP=150u LAMBDA=0.04 CGSO=0.15n CGDO=0.15n)
Vsc sc 0 DC {VDD_SCALE}
Vdd vdd 0 PWL(0 0 1n {0.9*VDD_SCALE})
Vctrl varctrl 0 PWL(0 0.45 1n 0.45)
L1 vdd p 120p
L2 vdd n 120p
Rp1 vdd p 250
Rp2 vdd n 250
Cvar1 p varctrl 200f
Cvar2 n varctrl 200f
Cfix p n 150f
M1 p n t 0 NM W=12u L=45n
M2 n p t 0 NM W=12u L=45n
M3 vdd vdd t 0 PM W=8u L=45n
M4 vdd vdd t 0 PM W=8u L=45n
D1 p det 0 DIODE
D2 n det 0 DIODE
.model DIODE D (IS=1e-15)
Rdet det 0 10k
Cdet det 0 1p
E1 err 0 det vref 1000
Vref vref 0 DC 0.55
M5 err vdd t 0 NM W=6u L=45n
Ikick 0 p PULSE(0 200u 0 1p 1p 5p 1)
.ic v(p)=0.45 v(n)=0.45
.tran 0.02p 20n uic
.control
run
let vd = v(p) - v(n)
let vctrl_start = 0.1
let vctrl_stop = 0.8
let vctrl_step = (vctrl_stop - vctrl_start)/9
alter vctrl dc $&vctrl_start
run
meas tran f0 find vd at=18n
meas tran a0 max vd from=15n to=20n
meas tran amin0 min vd from=15n to=20n
let i = 1
while i < 10
  let vctrl_new = vctrl_start + i*vctrl_step
  alter vctrl dc $&vctrl_new
  run
  meas tran f$&i find vd at=18n
  meas tran amax$&i max vd from=15n to=20n
  meas tran amin$&i min vd from=15n to=20n
  let i = i + 1
end
let fmin = min(f0,f1,f2,f3,f4,f5,f6,f7,f8,f9)
let fmax = max(f0,f1,f2,f3,f4,f5,f6,f7,f8,f9)
let tuning_range_percent = (fmax - fmin)/((fmax + fmin)/2)*100
let amax_all = max(amax1,amax2,amax3,amax4,amax5,amax6,amax7,amax8,amax9,a0)
let amin_all = min(amin1,amin2,amin3,amin4,amin5,amin6,amin7,amin8,amin9,amin0)
let amplitude_ripple_mv = (amax_all - amin_all)*1000
alter vctrl dc 0.45
run
meas tran vmax max vd from=15n to=20n
meas tran vmin min vd from=15n to=20n
let vamp_vpp = vmax - vmin
meas tran t1 when vd=0 rise=800
meas tran t2 when vd=0 rise=900
let osc_freq_hz = 100/(t2 - t1)
.noise v(p) Vctrl lin 5 27.999g 28.001g 0
setplot noise1
let nf_db_v = 10*log10(inoise_spectrum^2/(4*1.380649e-23*300.15*50))
let nf_pt = nf_db_v[2]
let carrier_power = (vamp_vpp/2/2)^2/250
let pn_1mhz_dbc_hz = nf_pt - 10*log10(carrier_power)
setplot tran1
alter vctrl dc 0.45
.ic v(p)=0 v(n)=0
run
meas tran vstart max vd from=1n to=5n
let startup_margin_db = 20*log10(vstart/1e-6)
echo "RESULT tuning_range_percent = $&tuning_range_percent"
echo "RESULT pn_1mhz_dbc_hz = $&pn_1mhz_dbc_hz"
echo "RESULT amplitude_ripple_mv = $&amplitude_ripple_mv"
echo "RESULT startup_margin_db = $&startup_margin_db"
quit
.endc
.end
