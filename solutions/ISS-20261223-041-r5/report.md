# 驗收報告 — ISS-20261223-041-r5｜Bandgap Reference with PSRR and Startup Trade-off

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_tc_ppm_per_c` | <= | 50 ppm/C | 160.541 | [157.307, 160.541, 155.41] | ❌ FAIL |
| `psrr_1mhz_db` | >= | 45 dB | 77.3815 | [77.5552, 77.3815, 77.6963] | ✅ PASS |
| `startup_max_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `iq_quiescent_ua` | <= | 5 uA | 17.2299 | [17.1162, 16.8981, 17.2299] | ❌ FAIL |

- 參考範例庫：analog_bandgap_banba, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=77.3815(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=160.541(FAIL)；psrr_1mhz_db=77.3815(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=17.2299(FAIL)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=160.541(FAIL)；psrr_1mhz_db=77.3815(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=17.2299(FAIL)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
3e-25
vref                                         0
c                                  1.51629e-25
vref_f                                       0
eamp#branch                                  0
vsc#branch                                   0
vdd#branch                         8.92092e-32
 meas tran tst when v(vref_f)=0.513746 rise=1 failed!
RESULT vref_tc_ppm_per_c = 157.307
RESULT psrr_1mhz_db = 77.5552
RESULT startup_max_cycles = 
RESULT iq_quiescent_ua = 17.1162
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Warning from checkvalid: vector t_start_us is not available or has zero length.
Error: RHS "t_start_us*1e6" invalid
Error: &tran1.startup_cycles: no such variable.
```
### SS_hot（ok）
```
7e-20
vref                               -2.1402e-23
c                                   -8.481e-21
vref_f                             -2.1402e-23
eamp#branch                                  0
vsc#branch                                   0
vdd#branch                          1.2829e-25
 meas tran tst when v(vref_f)=0.504282 rise=1 failed!
RESULT vref_tc_ppm_per_c = 160.541
RESULT psrr_1mhz_db = 77.3815
RESULT startup_max_cycles = 
RESULT iq_quiescent_ua = 16.8981
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Warning from checkvalid: vector t_start_us is not available or has zero length.
Error: RHS "t_start_us*1e6" invalid
Error: &tran1.startup_cycles: no such variable.
```
### FF_cold（ok）
```
93e-32
vref                                1.8354e-15
c                                  5.29211e-30
vref_f                              1.8354e-15
eamp#branch                                  0
vsc#branch                                   0
vdd#branch                         -1.8354e-20
 meas tran tst when v(vref_f)=0.519108 rise=1 failed!
RESULT vref_tc_ppm_per_c = 155.41
RESULT psrr_1mhz_db = 77.6963
RESULT startup_max_cycles = 
RESULT iq_quiescent_ua = 17.2299
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Warning from checkvalid: vector t_start_us is not available or has zero length.
Error: RHS "t_start_us*1e6" invalid
Error: &tran1.startup_cycles: no such variable.
```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
