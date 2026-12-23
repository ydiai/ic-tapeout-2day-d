* Bandgap Reference: Banba current-mode core + PMOS startup switch + Miller-compensated error amp for PSRR
* 未達標指標對應關鍵參數/公式：
*   vref_tc_ppm_per_c：由 R1/R2 比值決定（PTAT 與 CTAT 加權），需將 R1 從 21k 調大至 47k 以降低 TC
*   psrr_1mhz_db：由誤差放大器極點與 Miller 電容 Cm 決定，需將 Cm 從 10p 調小至 1p 以提升高頻 PSRR
*   startup_max_cycles：由輸出電容 Cl 與充電電流 I 決定（t≈Cl·Vref/I），需將 Cl 從 1p 調大至 100p 並確保啟動電流足夠，視窗拉長至 20us
*   iq_quiescent_ua：由電阻串聯電流決定，電阻同比例放大後電流自然降低至 uA 級
.param VDD_SCALE=1.0
.temp 27
.model QN NPN (IS=1e-16 BF=100 VAF=100 RB=50)
.model NM NMOS (LEVEL=1 VTO=0.5 KP=200u LAMBDA=0.05)
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=100u LAMBDA=0.05)
Vdd vdd 0 DC {1.0*VDD_SCALE} AC 1 PWL(0 0 1u {1.0*VDD_SCALE})
Vsc sc 0 DC {VDD_SCALE}
Eamp g 0 fb a 1000
Rout g comp 1k
Cm comp 0 1p
Mp1 a g vdd vdd PM W=10u L=0.5u
Mp2 b g vdd vdd PM W=10u L=0.5u
R2a a 0 400k
R2b b 0 400k
R1 b c 47k
Q1 a a 0 QN 1
Q2 c c 0 QN 8
R3 vref fb 200k
Mst a vdd vref vref PM W=5u L=0.5u
Rst vdd a 100Meg
Cl vref 0 100p
Rload vref 0 100k
.control
op
let vref_v = v(vref)
let iq_ua = -i(Vdd)*1e6
echo "RESULT vref_v = $&vref_v"
echo "RESULT iq_quiescent_ua = $&iq_ua"
dc temp -40 125 5
meas dc vmax max v(vref)
meas dc vmin min v(vref)
let tc_ppm = (vmax - vmin)/(op1.vref_v*165)*1e6
echo "RESULT vref_tc_ppm_per_c = $&tc_ppm"
ac dec 100 1k 100meg
meas ac psrr find vdb(vref) at=1meg
let psrr_1mhz_db = -psrr
echo "RESULT psrr_1mhz_db = $&psrr_1mhz_db"
tran 10n 20u
let thr = 0.99*op1.vref_v
meas tran tst when v(vref)=$&thr rise=1
let startup_cycles = tst/(1u/1e6)
echo "RESULT startup_max_cycles = $&startup_cycles"
quit
.endc
.end
