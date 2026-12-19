# 驗收報告 — ISS-20261220-013-r1｜Low-Power 100MHz Colpitts LC Oscillator with Fast Startup

- 結論：✅ **全部 spec 在最差情境下 PASS**（2 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `osc_freq_mhz` | between | [98, 102] MHz | 101.546 | [101.546, 101.512, 101.546] | ✅ PASS |
| `startup_us` | <= | 3 us | 0.0613018 | [0.0511993, 0.0613018, 0.0507628] | ✅ PASS |
| `vamp_vpp` | between | [0.6, 1.2] V | 0.746832 | [0.746832, 0.816057, 0.812496] | ✅ PASS |
| `power_mw` | <= | 5 mW | 1.98945 | [1.73079, 1.74367, 1.98945] | ✅ PASS |

- 參考範例庫：rf_colpitts_bjt, rf_lc_oscillator（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- `response.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪：osc_freq_mhz=84.3727(FAIL)；startup_us=0.0853821(PASS)；vamp_vpp=0.61822(PASS)；power_mw=1.89158(PASS)
- 第 2 輪：osc_freq_mhz=101.546(PASS)；startup_us=0.0613018(PASS)；vamp_vpp=0.746832(PASS)；power_mw=1.98945(PASS)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
61
e                                     0.281955
c                                      1.79857
int                                        1.8
l1#branch                          0.000715657
vdd#branch                        -0.000772356


No. of Data Rows : 50017
vmax                =  2.158069e+00 at=  3.508350e-06
vmin                =  1.411237e+00 at=  3.612150e-06
t1                  =  2.954452e-06
t2                  =  3.446841e-06
ts                  =  5.119933e-08
iavg                =  -9.615510e-04 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.800000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 101.546
RESULT startup_us = 0.0511993
RESULT vamp_vpp = 0.746832
RESULT power_mw = 1.73079
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### SS_hot（ok）
```
97
e                                     0.328181
c                                      1.61833
int                                       1.62
l1#branch                          0.000832983
vdd#branch                        -0.000885405


No. of Data Rows : 50017
vmax                =  2.013106e+00 at=  3.519350e-06
vmin                =  1.197049e+00 at=  3.504950e-06
t1                  =  2.955439e-06
t2                  =  3.447991e-06
ts                  =  6.130182e-08
iavg                =  -1.076342e-03 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.620000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 101.512
RESULT startup_us = 0.0613018
RESULT vamp_vpp = 0.816057
RESULT power_mw = 1.74367
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### FF_cold（ok）
```
05
e                                     0.279879
c                                      1.97858
int                                       1.98
l1#branch                          0.000710391
vdd#branch                        -0.000772192


No. of Data Rows : 50017
vmax                =  2.366336e+00 at=  3.606650e-06
vmin                =  1.553840e+00 at=  3.641550e-06
t1                  =  2.954264e-06
t2                  =  3.446654e-06
ts                  =  5.076282e-08
iavg                =  -1.004773e-03 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.980000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 101.546
RESULT startup_us = 0.0507628
RESULT vamp_vpp = 0.812496
RESULT power_mw = 1.98945
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
