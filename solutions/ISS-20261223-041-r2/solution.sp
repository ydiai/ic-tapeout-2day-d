* Bandgap Reference: Banba current-mode core + VCVS error amp + RC startup + Miller-compensated PSRR network
* 未達標指標由以下參數/公式決定：
*   vref_tc_ppm_per_c：R1/R2 比例決定 PTAT 與 CTAT 加權（調大 R1 降低 TC）；
*   startup_max_cycles：Rst、Cs 與 Mstart 決定啟動電流斜率與穩態到達時間；
*   iq_quiescent_ua：R2a/R2b/R3/Rload 總電阻與 Vbe 決定靜態電流（需電阻放大至數百 kΩ～MΩ）；
*   psrr_1mhz_db：Cm 與誤差放大器極點決定高頻電源抑制（需加大 Cm 並確保 1MHz 足夠衰減）。
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)
.model NM NMOS (LEVEL=1 VTO=0.4 KP=200u LAMBDA=0.05)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=100u LAMBDA=0.05)
Vdd vdd 0 DC {1.0*VDD_SCALE} AC 1 PWL(0 0 1u {1.0*VDD_SCALE})
Vsc sc 0 DC {VDD_SCALE}
* Startup network: Rst + Cs creates delayed bias current to exit zero-current state
Rst vdd a 2Meg
Cs a 0 10n
Mstart a a 0 0 NM W=1u L=0.5u
* Error amplifier (VCVS with Miller pole for PSRR)
Eamp g 0 b a 1000
Cm g 0 100p
* PMOS current mirror
Mp1 a g vdd vdd PM W=10u L=0.5u
Mp2 b g vdd vdd PM W=10u L=0.5u
Mp3 vref g vdd vdd PM W=10u L=0.5u
* Banba core: Vbe CTAT + dVbe PTAT
R2a a 0 100k
R2b b 0 100k
R1 b c 20k
Q1 a a 0 QN 1
Q2 c c 0 QN 8
R3 vref 0 100k
Cl vref 0 1p
* Load for PSRR measurement
Rload vref 0 100k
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
tran 1n 10u
meas tran tst when v(vref)=0.9*op1.vref_v rise=1
let t_start_us = tst*1e6
echo "RESULT vref_v = $&op1.vref_v"
echo "RESULT vref_tc_ppm_per_c = $&dc1.tc_ppm"
echo "RESULT psrr_1mhz_db = $&ac1.psrr_1mhz_db"
echo "RESULT iq_quiescent_ua = $&op1.iq_ua"
echo "RESULT startup_max_cycles = $&tran1.t_start_us"
quit
.endc
.end
