# 驗收報告 — ISS-20261218-002｜Colpitts LC 振盪器

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `osc_freq_mhz` | between | [98, 102] MHz | — | [None, None, None] | ❔ UNKNOWN |
| `startup_us` | <= | 3 us | — | [None, None, None] | ❔ UNKNOWN |
| `vamp_vpp` | between | [0.6, 1.2] V | — | [None, None, None] | ❔ UNKNOWN |
| `power_mw` | <= | 5 mW | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=None(UNKNOWN)；vamp_vpp=None(UNKNOWN)；power_mw=None(UNKNOWN)
- 第 2 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=None(UNKNOWN)；vamp_vpp=None(UNKNOWN)；power_mw=None(UNKNOWN)
- 第 3 輪：osc_freq_mhz=None(UNKNOWN)；startup_us=None(UNKNOWN)；vamp_vpp=None(UNKNOWN)；power_mw=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```
le or has zero length.
Error: RHS "g0 - 3.0103" invalid
Error: &tgt: no such variable.

Error: measure  f3db  find(WHEN) : bad syntax
Error: &f3db: no such variable.
Using SPARSE 1.3 as Direct Linear Solver

Error: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : bad syntax, cannot evaluate right hand side of from=t1+0
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "t2 - t1" invalid
Warning from checkvalid: vector period is not available or has zero length.
Error: RHS "1/period/1e6" invalid
Error: &fmhz: no such variable.

Error: measure  p_avg  avg(TRIG) : no such vector as 'i(vdd)*v(vdd)'
Warning from checkvalid: vector p_avg is not available or has zero length.
Error: RHS "p_avg/1e-3" invalid
Error: &p_mw: no such variable.

```
### SS_hot（失敗）
```
rror: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : bad syntax, cannot evaluate right hand side of from=t1+0
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "t2 - t1" invalid
Warning from checkvalid: vector period is not available or has zero length.
Error: RHS "1/period/1e6" invalid
Error: &fmhz: no such variable.

Error: measure  t_startup  when(WHEN) : out of interval
Warning from checkvalid: vector t_startup is not available or has zero length.
Error: RHS "t_startup*1e6" invalid
Error: &startup_us: no such variable.

Error: measure  p_avg  avg(TRIG) : no such vector as 'i(vdd)*v(vdd)'
Warning from checkvalid: vector p_avg is not available or has zero length.
Error: RHS "p_avg/1e-3" invalid
Error: &p_mw: no such variable.

```
### FF_cold（失敗）
```
rror: measure  t1  when(WHEN) : out of interval

Error: measure  t2  when(WHEN) : bad syntax, cannot evaluate right hand side of from=t1+0
Warning from checkvalid: vector t2 is not available or has zero length.
Error: RHS "t2 - t1" invalid
Warning from checkvalid: vector period is not available or has zero length.
Error: RHS "1/period/1e6" invalid
Error: &fmhz: no such variable.

Error: measure  t_startup  when(WHEN) : out of interval
Warning from checkvalid: vector t_startup is not available or has zero length.
Error: RHS "t_startup*1e6" invalid
Error: &startup_us: no such variable.

Error: measure  p_avg  avg(TRIG) : no such vector as 'i(vdd)*v(vdd)'
Warning from checkvalid: vector p_avg is not available or has zero length.
Error: RHS "p_avg/1e-3" invalid
Error: &p_mw: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
