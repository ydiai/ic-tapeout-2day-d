* Ultra‑Low‑Drift Bandgap Reference with 50 mVpp 1 MHz supply ripple
.param VDD_SCALE=1.0
.temp 27

*--- 65 nm CMOS models -------------------------------------------------
.model NMOS NMOS (LEVEL=1 VTO=0.4 KP=120u)
.model PMOS PMOS (LEVEL=1 VTO=-0.4 KP=80u)
.model QN NPN (IS=1e-15 BF=150 VAF=100)

*--- Power supply with ripple -----------------------------------------
Vdd vdd 0 DC {1.2*VDD_SCALE} AC 0 SIN(0 {0.025*VDD_SCALE} 1MEG)

*--- Band‑gap core ----------------------------------------------------
* Bias network
Rbias np 0 10k
Ib  ib 0 DC 0

* PTAT current mirror (NMOS)
Mmir np np vdd vdd NMOS W=1u L=0.05u

* NPN devices for CTAT and PTAT generation
Q1  np nref 0 QN          ; CTAT (Vbe)
Q2  np nref 0 QN          ; replica for PTAT (ΔVbe)

* CTAT voltage (Vbe) – modeled as VCVS with gain 1
Ectat vctat 0 np 0 1k

* PTAT voltage (ΔVbe) – modeled as VCVS with gain 1
Eptat vptat 0 np 0 1k

* Summing node – ideal op‑amp (large gain VCVS)
Eamp vref 0 vctat 0 1 vptat 0 1

*--- Load & output ----------------------------------------------------
Rload vref 0 10k
Cout vref 0 0.5p

*--- Startup kick (short current pulse) -------------------------------
Ikick 0 np PULSE(0 1m 0 1n 1n 5n 1)

*--- AC analysis for PSRR --------------------------------------------
.ac dec 100 1k 10meg
.control
run
* PSRR: gain from supply to Vref (supply is Vdd)
meas ac g0 find vdb(vref) at=1k
let tgt = g0 - 60
meas ac psrr_db when vdb(vref)=$&tgt cross=last
echo "RESULT psrr_db = $&psrr_db"
quit
.endc

*--- Transient analysis (temperature sweep) -------------------------
.step temp -40 125 165
.tran 0.01u 10u uic
.control
run
* Steady‑state Vref (average over last 1 µs)
meas tran vref_final avg v(vref) from=9u to=10u
let vref_nominal_mv = vref_final*1000
echo "RESULT vref_nominal_mv = $&vref_nominal_mv"

* Startup time: reach 99.9 % of final value
let vthr_start = vref_final*0.999
meas tran t_start when v(vref)=$&vthr_start rise=1
let startup_time_ns = t_start*1e9
echo "RESULT startup_time_ns = $&startup_time_ns"

* Ripple‑induced error (0‑5 µs window)
meas tran vmax max v(vref) from=0 to=5u
meas tran vmin min v(vref) from=0 to=5u
let vamp_vpp = (vmax - vmin)*1000
let vref_error_ppm = vamp_vpp*1e3/vref_nominal_mv
echo "RESULT vref_error_ppm = $&vref_error_ppm"

* Temperature coefficient (average at -40 °C and 125 °C)
meas tran vref_Tavg avg v(vref) from=9u to=10u
.if $temp == -40
  let vref_Tneg = vref_Tavg
.endif
.if $temp == 125
  let vref_Tpos = vref_Tavg
.endif
quit
.endc

*--- Post‑process temperature coefficient after sweep -----------------
.control
run
let deltaV = vref_Tpos - vref_Tneg
let deltaT = 165
let tempco_ppm_per_c = (deltaV/vref_nominal_mv)/deltaT*1e6
echo "RESULT tempco_ppm_per_c = $&tempco_ppm_per_c"
quit
.endc
.end
