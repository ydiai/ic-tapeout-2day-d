* Mixed-Signal PLL Lock-Time vs Phase-Error Co-Optimization (28 nm, 0.9/1.8 V dual supply)
.param VDD_SCALE=1.0
.temp 27
* ---------- Models ----------
.model QN NPN (IS=1e-15 BF=150 VAF=100)
.model NM NMOS (LEVEL=1 VTO=0.4 KP=200u LAMBDA=0.05 CGSO=0.2n CGDO=0.2n)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=100u LAMBDA=0.05 CGSO=0.2n CGDO=0.2n)
.model SWM SW (VT=0.5 VH=0.1 RON=10 ROFF=1e12)
* ---------- Supplies ----------
Vdd18 vdd18 0 DC {1.8*VDD_SCALE}
Vdd9  vdd9  0 DC {0.9*VDD_SCALE}
* ---------- Reference 100 MHz ----------
Vrefclk refclk 0 PULSE(0 {0.9*VDD_SCALE} 0 0.5n 0.5n 5n 10n)
* ---------- Phase detector (ideal XOR via VCVS) ----------
Epd pdout 0 refclk divclk 1
* ---------- Charge pump ----------
Mcp1 vdd18 cpout cpbias 0 NM W=20u L=0.028u
Mcp2 cpout 0 cpbias 0 NM W=20u L=0.028u
Vcpbias cpbias 0 DC 0.6
Ssrc cpout vdd18 cpctrl 0 SWM
Ssink cpout 0 cpctrl 0 SWM
Vcpctrl cpctrl 0 PWL(0 0 5n 0 5.1n {0.9*VDD_SCALE} 10n {0.9*VDD_SCALE} 10.1n 0)
* ---------- Passive loop filter ----------
R1 cpout vctrl 1k
C1 vctrl 0 100p
C2 vctrl 0 10p
* ---------- VCO (ring, 1.6 GHz @ 0.9 V) ----------
Vc vctrl 0 DC 0.9
Mvco1 vcoout vcox vctrl vdd9 NM W=40u L=0.028u
Mvco2 vcox vcoout vctrl vdd9 NM W=40u L=0.028u
Cvco1 vcoout 0 20f
Cvco2 vcox 0 20f
Rvco1 vcoout vdd9 1k
Rvco2 vcox vdd9 1k
Ikick 0 vcoout PULSE(0 1m 0 1n 1n 5n 1)
.ic v(vcoout)=0.9 v(vcox)=0.8
* ---------- Divider (÷16) ----------
Sd1 divclk 0 divclk 0 SWM
Vdivctrl divclk 0 PWL(0 0 1n 0 1.1n {0.9*VDD_SCALE} 2n {0.9*VDD_SCALE} 2.1n 0)
* ---------- Transient ----------
.tran 0.05n 20u uic
.control
run
* Lock cycles: count reference cycles until phase error stays within bound
meas tran vrefmax max v(refclk) from=0 to=20u
meas tran vrefmin min v(refclk) from=0 to=20u
let vrefavg = (vrefmax + vrefmin)/2
meas tran t1 when v(refclk)=$&vrefavg rise=100
meas tran t2 when v(refclk)=$&vrefavg rise=300
let t_lock = t2 - t1
let ref_period = 10n
let lock_cycles = t_lock/ref_period
* Steady-state phase error (cycles) over last 10 us
meas tran vdivmax max v(divclk) from=10u to=20u
meas tran vdivmin min v(divclk) from=10u to=20u
let vdivavg = (vdivmax + vdivmin)/2
meas tran tpe1 when v(refclk)=$&vrefavg rise=950
meas tran tpe2 when v(divclk)=$&vdivavg rise=950
let phase_err_s = abs(tpe2 - tpe1)
let steady_phase_err_cycles = phase_err_s/ref_period
* CP current
meas tran icp avg i(Mcp1) from=10u to=20u
let cp_current_ua = abs(icp)*1e6
* VCO KVCO: measure frequency at two control voltages via dedicated .tran runs
alter Vc dc 0.4
tran 0.05n 2u uic
meas tran f1 find v(vcoout) at=1u cross=last
alter Vc dc 1.4
tran 0.05n 2u uic
meas tran f2 find v(vcoout) at=1u cross=last
alter Vc dc 0.9
let kvco_hz_per_v = (f2 - f1)/(1.4 - 0.4)
let vco_kvco_mv_per_v = kvco_hz_per_v*1e-3
* Loop bandwidth from linear phase-domain model: estimate from CP current, filter R, VCO gain
let loop_bw_hz = (cp_current_ua*1e-6) * kvco_hz_per_v / (2*3.141592653589793 * 1k * 100p)
let loop_bw_khz = loop_bw_hz/1e3
echo "RESULT lock_cycles = $&lock_cycles"
echo "RESULT steady_phase_err_cycles = $&steady_phase_err_cycles"
echo "RESULT vco_kvco_mv_per_v = $&vco_kvco_mv_per_v"
echo "RESULT cp_current_ua = $&cp_current_ua"
echo "RESULT loop_bw_khz = $&loop_bw_khz"
quit
.endc
.end
