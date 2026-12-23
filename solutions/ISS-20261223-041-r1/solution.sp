* 28nm Bandgap Reference: Banba core + VCVS error amp + RC PSRR network + startup resistor
.param VDD_SCALE=1.0
.temp 27
.options gmin=1e-10 reltol=1e-3 itl4=100
.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=100u LAMBDA=0.05)
Vsc sc 0 DC {VDD_SCALE}
Vdd vdd 0 DC {1.0*VDD_SCALE} AC 1 PWL(0 0 1u {1.0*VDD_SCALE})
Eamp g 0 b a 1000
Mp1 a g vdd vdd PM W=40u L=2u
Mp2 b g vdd vdd PM W=40u L=2u
Mp3 vref g vdd vdd PM W=40u L=2u
R2a a 0 20k
R2b b 0 20k
R1 b c 2.1k
Q1 a a 0 QN 1
Q2 c c 0 QN 8
R3 vref 0 10k
Rps vref cp 1k
Cps cp 0 100p
Cl vref 0 1p
Rst vdd a 20Meg
.control
op
let vref_v = v(vref)
let iq_ua = -i(Vdd)*1e6
dc temp -40 125 5
meas dc vmax max v(vref)
meas dc vmin min v(vref)
let tc_ppm = (vmax - vmin)/(op1.vref_v*165)*1e6
ac dec 100 1k 100meg
meas ac psrr find vdb(vref) at=1meg
let psrr_1mhz_db = -psrr
tran 1n 1u
meas tran tst when v(vref)=0.9*op1.vref_v rise=1
let startup_cycles = tst*1e6
echo "RESULT vref_tc_ppm_per_c = $&dc1.tc_ppm"
echo "RESULT psrr_1mhz_db = $&ac1.psrr_1mhz_db"
echo "RESULT startup_max_cycles = $&tran1.startup_cycles"
echo "RESULT iq_quiescent_ua = $&op1.iq_ua"
quit
.endc
.end
