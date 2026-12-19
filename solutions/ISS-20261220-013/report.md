# 驗收報告 — ISS-20261220-013｜Low-Power 100MHz Colpitts LC Oscillator with Fast Startup

- 結論：✅ **全部 spec 在最差情境下 PASS**（2 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `osc_freq_mhz` | between | [98, 102] MHz | 99.7944 | [99.831, 99.7944, 99.8375] | ✅ PASS |
| `startup_us` | <= | 3 us | 0.0521314 | [0.052061, 0.0521314, 0.0518366] | ✅ PASS |
| `vamp_vpp` | between | [0.6, 1.2] V | 0.665305 | [0.665305, 0.689211, 0.730129] | ✅ PASS |
| `power_mw` | <= | 5 mW | 2.05325 | [1.75802, 1.67093, 2.05325] | ✅ PASS |

- 參考範例庫：rf_colpitts_bjt, rf_lc_oscillator（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- `response.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=0.0668953(PASS)；vamp_vpp=0.0(FAIL)；power_mw=0.94445(PASS)
- 第 2 輪：osc_freq_mhz=99.7944(PASS)；startup_us=0.0521314(PASS)；vamp_vpp=0.665305(PASS)；power_mw=2.05325(PASS)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
7984
e                                     0.373576
c                                      1.79855
vdd_ind                                1.79855
l1#branch                          0.000725346
vdd#branch                        -0.000775696


No. of Data Rows : 50017
vmax                =  2.115182e+00 at=  3.508650e-06
vmin                =  1.449877e+00 at=  3.544150e-06
ts                  =  5.206104e-08
t1                  =  3.005326e-06
t2                  =  3.406003e-06
iavg                =  -9.766782e-04 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.800000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 99.831
RESULT startup_us = 0.052061
RESULT vamp_vpp = 0.665305
RESULT power_mw = 1.75802
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### SS_hot（ok）
```
76
e                                     0.413599
c                                      1.61839
vdd_ind                                1.61839
l1#branch                          0.000803052
vdd#branch                        -0.000849478


No. of Data Rows : 50017
vmax                =  1.948793e+00 at=  3.510050e-06
vmin                =  1.259582e+00 at=  3.505450e-06
ts                  =  5.213139e-08
t1                  =  3.006552e-06
t2                  =  3.407376e-06
iavg                =  -1.031441e-03 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.620000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 99.7944
RESULT startup_us = 0.0521314
RESULT vamp_vpp = 0.689211
RESULT power_mw = 1.67093
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### FF_cold（ok）
```
63
e                                     0.379706
c                                      1.97853
vdd_ind                                1.97853
l1#branch                          0.000737252
vdd#branch                        -0.000792188


No. of Data Rows : 50017
vmax                =  2.322601e+00 at=  3.508150e-06
vmin                =  1.592472e+00 at=  3.513650e-06
ts                  =  5.183659e-08
t1                  =  3.004859e-06
t2                  =  3.405510e-06
iavg                =  -1.036997e-03 from=  3.500000e-06 to=  5.000000e-06
vsup                =  1.980000e+00 from=  3.500000e-06 to=  5.000000e-06
RESULT osc_freq_mhz = 99.8375
RESULT startup_us = 0.0518366
RESULT vamp_vpp = 0.730129
RESULT power_mw = 2.05325
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
