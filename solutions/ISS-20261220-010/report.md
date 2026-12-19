# 驗收報告 — ISS-20261220-010｜Colpitts LC 振盪器

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `osc_freq_mhz` | between | [98, 102] MHz | — | [None, None, None] | ❔ UNKNOWN |
| `startup_us` | <= | 3 us | 0.0217205 | [0.0217205, 0.0217205, 0.0217205] | ✅ PASS |
| `vamp_vpp` | between | [0.6, 1.2] V | 0.0 | [0.0, 0.0, 0.0] | ❌ FAIL |
| `power_mw` | <= | 5 mW | 0.019602 | [0.0162, 0.013122, 0.019602] | ✅ PASS |

- 參考範例庫：rf_lc_oscillator, rf_lc_bandpass（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=None(UNKNOWN)；vamp_vpp=None(UNKNOWN)；power_mw=None(UNKNOWN)
- 第 2 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=5.20395(FAIL)；vamp_vpp=79.8726(FAIL)；power_mw=0.019603(PASS)
- 第 3 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=0.0217205(PASS)；vamp_vpp=0.0(FAIL)；power_mw=0.019602(PASS)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
t)=-0.05 rise=240 failed!

t_start             =  2.172046e-08
iavg                =  -9.000000e-06 from=  2.000000e-06 to=  6.000000e-06
vsup                =  1.800000e+00 from=  2.000000e-06 to=  6.000000e-06
RESULT osc_freq_mhz = 
RESULT startup_us = 0.0217205
RESULT vamp_vpp = 0
RESULT power_mw = 0.0162
ngspice-42 done
warning, model type mismatch in line
    q1 c out vb npn
Warning: Model issue on line 5 :
  .model npn bjt (level=1 is=1e-15 bf=150 vaf=100) ...
unrecognized parameter (bjt) - ignored

Using SPARSE 1.3 as Direct Linear Solver

Error: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : out of interval
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "40/(t2-t1)/1e6" invalid
Error: &osc_freq_mhz: no such variable.

```
### SS_hot（ok）
```
=-0.05 rise=240 failed!

t_start             =  2.172046e-08
iavg                =  -8.100023e-06 from=  2.000000e-06 to=  6.000000e-06
vsup                =  1.620000e+00 from=  2.000000e-06 to=  6.000000e-06
RESULT osc_freq_mhz = 
RESULT startup_us = 0.0217205
RESULT vamp_vpp = 0
RESULT power_mw = 0.013122
ngspice-42 done
warning, model type mismatch in line
    q1 c out vb npn
Warning: Model issue on line 5 :
  .model npn bjt (level=1 is=1e-15 bf=150 vaf=100) ...
unrecognized parameter (bjt) - ignored

Using SPARSE 1.3 as Direct Linear Solver

Error: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : out of interval
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "40/(t2-t1)/1e6" invalid
Error: &osc_freq_mhz: no such variable.

```
### FF_cold（ok）
```
=-0.05 rise=240 failed!

t_start             =  2.172046e-08
iavg                =  -9.900001e-06 from=  2.000000e-06 to=  6.000000e-06
vsup                =  1.980000e+00 from=  2.000000e-06 to=  6.000000e-06
RESULT osc_freq_mhz = 
RESULT startup_us = 0.0217205
RESULT vamp_vpp = 0
RESULT power_mw = 0.019602
ngspice-42 done
warning, model type mismatch in line
    q1 c out vb npn
Warning: Model issue on line 5 :
  .model npn bjt (level=1 is=1e-15 bf=150 vaf=100) ...
unrecognized parameter (bjt) - ignored

Using SPARSE 1.3 as Direct Linear Solver

Error: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : out of interval
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "40/(t2-t1)/1e6" invalid
Error: &osc_freq_mhz: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
