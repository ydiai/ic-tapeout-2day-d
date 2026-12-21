# 驗收報告 — ISS-20261221-027｜Ultra-Stable Bandgap Reference under Aggressive Supply Ripple

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_target_ppm` | between | [995000, 1005000] ppm | — | [None, None, None] | ❔ UNKNOWN |
| `temp_coeff_ppm_per_c` | <= | 0.5 ppm/°C | — | [None, None, None] | ❔ UNKNOWN |
| `ripple_error_ppm` | <= | 20 ppm | — | [None, None, None] | ❔ UNKNOWN |
| `startup_time_ns` | <= | 500 ns | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：analog_ldo_behavioral, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：vref_target_ppm=None(UNKNOWN)；temp_coeff_ppm_per_c=None(UNKNOWN)；ripple_error_ppm=None(UNKNOWN)；startup_time_ns=None(UNKNOWN)
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：vref_target_ppm=None(UNKNOWN)；temp_coeff_ppm_per_c=None(UNKNOWN)；ripple_error_ppm=None(UNKNOWN)；startup_time_ns=None(UNKNOWN)
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：vref_target_ppm=None(UNKNOWN)；temp_coeff_ppm_per_c=None(UNKNOWN)；ripple_error_ppm=None(UNKNOWN)；startup_time_ns=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 50
   Bad syntax: .if @temp==-40


ERROR: fatal error in ngspice, exit(1)

```
### SS_hot（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 50
   Bad syntax: .if @temp==-40


ERROR: fatal error in ngspice, exit(1)

```
### FF_cold（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 50
   Bad syntax: .if @temp==-40


ERROR: fatal error in ngspice, exit(1)

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
