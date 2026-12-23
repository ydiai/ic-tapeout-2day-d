# 驗收報告 — ISS-20261223-041｜Bandgap Reference with PSRR and Startup Trade-off

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_tc_ppm_per_c` | <= | 50 ppm/C | — | [None, None, None] | ❔ UNKNOWN |
| `psrr_1mhz_db` | >= | 45 dB | — | [None, None, None] | ❔ UNKNOWN |
| `startup_max_cycles` | <= | 200 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `iq_quiescent_ua` | <= | 5 uA | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：analog_cs_amp, analog_ldo_behavioral（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_max_cycles=None(UNKNOWN)；iq_quiescent_ua=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```
s may fail.!

doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with qn-instance q1


run simulation(s) aborted
Warning from checkvalid: vector vref is not available or has zero length.
Error: RHS "v(vref)" invalid
Warning from checkvalid: vector vref_pos125 is not available or has zero length.
Error: RHS "(vref_pos125 - vref_neg40)/(125 - (-40))" invalid
Warning from checkvalid: vector vref_slope is not available or has zero length.
Error: RHS "vref_slope/vref_27*1e6" invalid
Error: &vref_tc_ppm_per_c: no such variable.
Error: scale vector time, frequency or dc has no data.
Warning from checkvalid: vector vref_ac is not available or has zero length.
Error: RHS "-vref_ac" invalid
Error: &psrr_1mhz_db: no such variable.
Error: scale vector time, frequency or dc has no data.

```
### SS_hot（失敗）
```
s may fail.!

doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with qn-instance q1


run simulation(s) aborted
Warning from checkvalid: vector vref is not available or has zero length.
Error: RHS "v(vref)" invalid
Warning from checkvalid: vector vref_pos125 is not available or has zero length.
Error: RHS "(vref_pos125 - vref_neg40)/(125 - (-40))" invalid
Warning from checkvalid: vector vref_slope is not available or has zero length.
Error: RHS "vref_slope/vref_27*1e6" invalid
Error: &vref_tc_ppm_per_c: no such variable.
Error: scale vector time, frequency or dc has no data.
Warning from checkvalid: vector vref_ac is not available or has zero length.
Error: RHS "-vref_ac" invalid
Error: &psrr_1mhz_db: no such variable.
Error: scale vector time, frequency or dc has no data.

```
### FF_cold（失敗）
```
s may fail.!

doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with qn-instance q1


run simulation(s) aborted
Warning from checkvalid: vector vref is not available or has zero length.
Error: RHS "v(vref)" invalid
Warning from checkvalid: vector vref_pos125 is not available or has zero length.
Error: RHS "(vref_pos125 - vref_neg40)/(125 - (-40))" invalid
Warning from checkvalid: vector vref_slope is not available or has zero length.
Error: RHS "vref_slope/vref_27*1e6" invalid
Error: &vref_tc_ppm_per_c: no such variable.
Error: scale vector time, frequency or dc has no data.
Warning from checkvalid: vector vref_ac is not available or has zero length.
Error: RHS "-vref_ac" invalid
Error: &psrr_1mhz_db: no such variable.
Error: scale vector time, frequency or dc has no data.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
