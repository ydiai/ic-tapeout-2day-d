* Bandgap (Banba-style current-mode): PMOS mirror + VCVS error amp + diode-connected NPN pair (1x / 8x). Vref = R3*(Vbe/R2 + dVbe/R1)
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=100u LAMBDA=0.05)
Vdd vdd 0 DC {1.8*VDD_SCALE} AC 1 PWL(0 0 2u {1.8*VDD_SCALE})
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
Cl vref 0 1p
* 啟動電阻：避免停在全零狀態（零電流也是方程式的解）
Rst vdd a 20Meg
.control
op
let vref_v = v(vref)
let iq_ua = -i(Vdd)*1e6
dc temp -40 125 5
meas dc vmax max v(vref)
meas dc vmin min v(vref)
let tc_ppm = (vmax - vmin)/(op1.vref_v*165)*1e6
ac dec 10 1k 100meg
meas ac psrr find vdb(vref) at=1meg
let psrr_1mhz_db = -psrr
tran 20n 10u
let thr = 0.9*op1.vref_v
meas tran tst when v(vref)=$&thr rise=1
let t_start_us = tst*1e6
echo "RESULT vref_v = $&op1.vref_v"
echo "RESULT tc_ppm = $&dc1.tc_ppm"
echo "RESULT psrr_1mhz_db = $&ac1.psrr_1mhz_db"
echo "RESULT iq_ua = $&op1.iq_ua"
echo "RESULT t_start_us = $&tran1.t_start_us"
quit
.endc
.end
