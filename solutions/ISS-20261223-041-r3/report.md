# 驗收報告 — ISS-20261223-041-r3｜Bandgap Reference with PSRR and Startup Trade-off

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_tc_ppm_per_c` | <= | 50 ppm/C | 170.84 | [167.251, 170.84, 165.163] | ❌ FAIL |
| `psrr_1mhz_db` | >= | 45 dB | 140.471 | [140.759, 140.471, 140.966] | ✅ PASS |
| `startup_max_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `iq_quiescent_ua` | <= | 5 uA | 19.013 | [17.1671, 15.2433, 19.013] | ❌ FAIL |

- 參考範例庫：analog_bandgap_banba, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=170.84(FAIL)；psrr_1mhz_db=140.471(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=17.2845(FAIL)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=170.84(FAIL)；psrr_1mhz_db=140.471(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=19.013(FAIL)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=170.84(FAIL)；psrr_1mhz_db=140.471(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=19.013(FAIL)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
                      -------
sc                                           1
vdd                                          0
g                                  3.62788e-23
b                                  7.25984e-26
a                                  3.63196e-26
vref                                         0
c                                  7.28259e-26
eamp#branch                       -3.62788e-27
vdd#branch                        -5.31935e-31
vsc#branch                                   0
 meas tran tst when v(vref)=0.286276 rise=1 failed!
RESULT startup_max_cycles = 
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_max_cycles: no such variable.
```
### SS_hot（ok）
```
                      -------
sc                                         0.9
vdd                                          0
g                                 -4.28703e-20
b                                   3.4787e-23
a                                  7.76573e-23
vref                                         0
c                                  3.50792e-23
eamp#branch                        4.28703e-24
vdd#branch                        -5.44591e-28
vsc#branch                                   0
 meas tran tst when v(vref)=0.280849 rise=1 failed!
RESULT startup_max_cycles = 
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_max_cycles: no such variable.
```
### FF_cold（ok）
```
                      -------
sc                                         1.1
vdd                                          0
g                                  -4.0426e-28
b                                 -2.11865e-31
a                                  1.92395e-31
vref                               -5.9282e-32
c                                  -2.1367e-31
eamp#branch                         4.0426e-32
vdd#branch                         1.20784e-36
vsc#branch                                   0
 meas tran tst when v(vref)=0.289314 rise=1 failed!
RESULT startup_max_cycles = 
ngspice-42 done
Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_max_cycles: no such variable.
```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
