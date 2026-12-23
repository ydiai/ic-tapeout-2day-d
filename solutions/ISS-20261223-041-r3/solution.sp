* 28nm Bulk CMOS Bandgap Reference: Banba core + VCVS error amp + RC PSRR compensation + startup resistor
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)
.model NM NMOS (LEVEL=1 VTO=0.4 KP=200u LAMBDA=0.05)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=100u LAMBDA=0.05)
Vsc sc 0 DC {VDD_SCALE}
Vdd vdd 0 DC {1.0*VDD_SCALE} AC 1 PWL(0 0 1u {1.0*VDD_SCALE})
Eamp g 0 b a 1000
Rpole g 0 10k
Cpole g 0 1n
Mp1 a g vdd vdd PM W=10u L=0.5u
Mp2 b g vdd vdd PM W=10u L=0.5u
Mp3 vref g vdd vdd PM W=10u L=0.5u
R2a a 0 200k
R2b b 0 200k
R1 b c 21k
Q1 a a 0 QN 1
Q2 c c 0 QN 8
R3 vref 0 100k
Cpsrr vref 0 100n
Cl vref 0 1p
Rst vdd a 200Meg
Rload vref 0 100k
.control
op
let vref_v = v(vref)
let iq_ua = -i(Vdd)*1e6*v(sc)
echo "RESULT vref_v = $&vref_v"
echo "RESULT iq_quiescent_ua = $&iq_ua"
dc temp -40 125 5
meas dc vmax max v(vref)
meas dc vmin min v(vref)
let tc_ppm = (vmax - vmin)/(op1.vref_v*165)*1e6
echo "RESULT vref_tc_ppm_per_c = $&dc1.tc_ppm"
ac dec 100 1k 100meg
meas ac psrr find vdb(vref) at=1meg
let psrr_1mhz_db = -psrr
echo "RESULT psrr_1mhz_db = $&ac1.psrr_1mhz_db"
tran 1n 1u
let thr = 0.99*op1.vref_v
meas tran tst when v(vref)=$&thr rise=1
let startup_max_cycles = tst*1e6
echo "RESULT startup_max_cycles = $&tran1.startup_max_cycles"
quit
.endc
.end
