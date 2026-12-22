# 驗收報告 — ISS-20261222-039｜Mixed-Signal PLL Lock-Time vs Phase-Error Co-Optimization

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `lock_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `steady_phase_err_cycles` | <= | 2 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `vco_kvco_mv_per_v` | between | [80, 150] mV/V | — | [None, None, None] | ❔ UNKNOWN |
| `cp_current_ua` | between | [10, 100] uA | — | [None, None, None] | ❔ UNKNOWN |
| `loop_bw_khz` | between | [200, 800] kHz | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：rf_lc_oscillator, mixed_cdac_msb（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- `response.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：`let vco_kvco_mv_per_v = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到；`let loop_bw_khz = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：lock_cycles=None(UNKNOWN)；steady_phase_err_cycles=None(UNKNOWN)；vco_kvco_mv_per_v=None(UNKNOWN)；cp_current_ua=None(UNKNOWN)；loop_bw_khz=None(UNKNOWN)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：lock_cycles=None(UNKNOWN)；steady_phase_err_cycles=None(UNKNOWN)；vco_kvco_mv_per_v=None(UNKNOWN)；cp_current_ua=None(UNKNOWN)；loop_bw_khz=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
inear Solver
Using SPARSE 1.3 as Direct Linear Solver
Warning from checkvalid: vector f1 is not available or has zero length.
Error: RHS "(f2 - f1)/(1.4 - 0.4)" invalid
Warning from checkvalid: vector kvco_hz_per_v is not available or has zero length.
Error: RHS "kvco_hz_per_v*1e-3" invalid
Warning from checkvalid: vector cp_current_ua is not available or has zero length.
Error: RHS "(cp_current_ua*1e-6) * kvco_hz_per_v / (2*3.141592653589793 * 1k * 100p)" invalid
Warning from checkvalid: vector loop_bw_hz is not available or has zero length.
Error: RHS "loop_bw_hz/1e3" invalid
Error: &lock_cycles: no such variable.
Error: &steady_phase_err_cycles: no such variable.
Error: &vco_kvco_mv_per_v: no such variable.
Error: &cp_current_ua: no such variable.
Error: &loop_bw_khz: no such variable.

```
### SS_hot（ok）
```
inear Solver
Using SPARSE 1.3 as Direct Linear Solver
Warning from checkvalid: vector f1 is not available or has zero length.
Error: RHS "(f2 - f1)/(1.4 - 0.4)" invalid
Warning from checkvalid: vector kvco_hz_per_v is not available or has zero length.
Error: RHS "kvco_hz_per_v*1e-3" invalid
Warning from checkvalid: vector cp_current_ua is not available or has zero length.
Error: RHS "(cp_current_ua*1e-6) * kvco_hz_per_v / (2*3.141592653589793 * 1k * 100p)" invalid
Warning from checkvalid: vector loop_bw_hz is not available or has zero length.
Error: RHS "loop_bw_hz/1e3" invalid
Error: &lock_cycles: no such variable.
Error: &steady_phase_err_cycles: no such variable.
Error: &vco_kvco_mv_per_v: no such variable.
Error: &cp_current_ua: no such variable.
Error: &loop_bw_khz: no such variable.

```
### FF_cold（ok）
```
inear Solver
Using SPARSE 1.3 as Direct Linear Solver
Warning from checkvalid: vector f1 is not available or has zero length.
Error: RHS "(f2 - f1)/(1.4 - 0.4)" invalid
Warning from checkvalid: vector kvco_hz_per_v is not available or has zero length.
Error: RHS "kvco_hz_per_v*1e-3" invalid
Warning from checkvalid: vector cp_current_ua is not available or has zero length.
Error: RHS "(cp_current_ua*1e-6) * kvco_hz_per_v / (2*3.141592653589793 * 1k * 100p)" invalid
Warning from checkvalid: vector loop_bw_hz is not available or has zero length.
Error: RHS "loop_bw_hz/1e3" invalid
Error: &lock_cycles: no such variable.
Error: &steady_phase_err_cycles: no such variable.
Error: &vco_kvco_mv_per_v: no such variable.
Error: &cp_current_ua: no such variable.
Error: &loop_bw_khz: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
