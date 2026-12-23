# 驗收報告 — ISS-20261223-041-r1｜Bandgap Reference with PSRR and Startup Trade-off

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_tc_ppm_per_c` | <= | 50 ppm/C | 1379.71 | [12.2596, 1379.71, 12.4391] | ❌ FAIL |
| `psrr_1mhz_db` | >= | 45 dB | 59.628 | [59.8976, 59.628, 60.0868] | ✅ PASS |
| `startup_max_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `iq_quiescent_ua` | <= | 5 uA | 180.031 | [179.458, 180.031, 178.666] | ❌ FAIL |

- 參考範例庫：analog_bandgap_banba, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=1379.71(FAIL)；psrr_1mhz_db=59.628(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=180.031(FAIL)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=1379.71(FAIL)；psrr_1mhz_db=59.628(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=180.031(FAIL)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
 used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.

Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_cycles: no such variable.

```
### SS_hot（ok）
```
 used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.

Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_cycles: no such variable.

```
### FF_cold（ok）
```
 used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.
Using SPARSE 1.3 as Direct Linear Solver
Note: vdd: dc value used for op instead of transient time=0 value.

Error: measure  tst  when(WHEN) : out of interval
Warning from checkvalid: vector tst is not available or has zero length.
Error: RHS "tst*1e6" invalid
Error: &tran1.startup_cycles: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
