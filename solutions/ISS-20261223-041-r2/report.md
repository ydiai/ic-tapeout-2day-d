# 驗收報告 — ISS-20261223-041-r2｜Bandgap Reference with PSRR and Startup Trade-off

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_tc_ppm_per_c` | <= | 50 ppm/C | 3048.72 | [3048.72, 2073.32, 2711.32] | ❌ FAIL |
| `psrr_1mhz_db` | >= | 45 dB | 54.8116 | [67.6191, 54.8116, 69.0233] | ✅ PASS |
| `startup_max_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `iq_quiescent_ua` | <= | 5 uA | 19.7541 | [13.5539, 19.7541, 15.2922] | ❌ FAIL |

- 參考範例庫：analog_bandgap_banba, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=54.8116(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=54.8116(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=3048.72(FAIL)；psrr_1mhz_db=54.8116(PASS)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=19.7541(FAIL)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```
alue used for op instead of transient time=0 value.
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
Error: &tran1.t_start_us: no such variable.

```
### SS_hot（ok）
```
alue used for op instead of transient time=0 value.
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
Error: &tran1.t_start_us: no such variable.

```
### FF_cold（ok）
```
alue used for op instead of transient time=0 value.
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
Error: &tran1.t_start_us: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
