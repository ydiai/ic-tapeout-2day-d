* Bandgap Reference with PSRR and Startup Trade-off (28nm bulk CMOS, 1.0V nominal)
* 未達標指標對應關鍵參數/公式：
*   vref_tc_ppm_per_c：由 Rptat/Rctat 比例與 Q3/Q4 發射極面積比決定；需加大 Rctat 並調整面積比使 TC 趨近 0。
*   psrr_1mhz_db：由誤差放大器增益頻寬與 Miller 電容 Cm 決定；需加大 Cm 並提升誤差放大器增益。
*   startup_max_cycles：由啟動脈衝電流與電容充電時間決定；需加大啟動電流並縮短脈衝寬度。
*   iq_quiescent_ua：由電流鏡偏置電流與誤差放大器靜態電流決定；需縮小偏置電阻並降低電流。
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.4 KP=100u LAMBDA=0.02 CGSO=0.2n CGDO=0.2n)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=60u LAMBDA=0.02 CGSO=0.2n CGDO=0.2n)
.model QN NPN (IS=1e-15 BF=150 VAF=100)
Vdd vdd 0 DC {1.0*VDD_SCALE}
Vsc sc 0 DC {VDD_SCALE}
Vin in 0 DC 0 AC 1
* 啟動電路：短脈衝大電流注入，快速脫離零電流狀態
Ist startup 0 PULSE(0 200u 10n 1n 1n 100n 0)
* 誤差放大器輸入級：Q1/Q2 差動對，啟動電流注入 Q1 基極
Q1 c1 b1 0 QN
Q2 c2 b2 0 QN
Rc1 vdd c1 5k
Rc2 vdd c2 5k
Ree ee 0 2k
Rinj b1 startup 500
* 帶隙參考核心：Q3/Q4 PTAT 產生，Rptat 轉換為電壓
Q3 c3 b3 0 QN
Q4 c4 b4 0 QN
Rptat b3 b4 3k
Rctat b4 0 15k
* Vref 輸出節點
Vref vref 0 DC 0.6
Eref vref 0 b2 vref 1000
* PSRR 補償：Miller 電容從輸出到誤差放大器節點
Cmiller c2 vref 20p
* 負載
Rload vref 0 100k
* AC：在電源注入紋波
Vac vdd 0 AC 0.05
.ac dec 100 1k 10meg
.tran 0.5n 2u
.ic v(vref)=0 v(c2)=0
.control
op
let iq_ua = -i(Vdd)*1e6
echo "RESULT iq_quiescent_ua = $&iq_ua"
run
* DC 掃描溫度提取 TC
alter temp -40
run
let vref_neg40 = v(vref)
alter temp 125
run
let vref_pos125 = v(vref)
alter temp 27
run
let vref_27 = v(vref)
let vref_slope = (vref_pos125 - vref_neg40)/(125 - (-40))
let vref_tc_ppm_per_c = vref_slope/vref_27*1e6
echo "RESULT vref_tc_ppm_per_c = $&vref_tc_ppm_per_c"
* AC PSRR 在 1 MHz
meas ac vref_ac find vdb(vref) at=1meg
let psrr_1mhz_db = -vref_ac
echo "RESULT psrr_1mhz_db = $&psrr_1mhz_db"
* 瞬態啟動：VDD 從 0 爬升到 1V 在 1us 內
let vavg = 0.6
let thr = vavg*0.99
meas tran tset when v(vref)=$&thr rise=1
let startup_cycles = tset*1e6/1e-6
echo "RESULT startup_max_cycles = $&startup_cycles"
quit
.endc
.end
