# 驗收報告 — ISS-20261222-031｜Ultra‑Low‑Drift Bandgap Reference under 50 mV Supply Ripple

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_nominal_mv` | between | [990.0, 1010.0] mV | — | [None, None, None] | ❔ UNKNOWN |
| `vref_error_ppm` | <= | 10 ppm | — | [None, None, None] | ❔ UNKNOWN |
| `startup_time_ns` | <= | 5000 ns | — | [None, None, None] | ❔ UNKNOWN |
| `psrr_db` | >= | 60 dB | — | [None, None, None] | ❔ UNKNOWN |
| `tempco_ppm_per_c` | between | [-8, 8] ppm/°C | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：analog_ldo_behavioral, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 2757 字元）：請縮短輸出並確保以 .end 結尾
  - LLM 原始回覆診斷：2757 字元、2 個 ``` 標記、finish=stop；開頭：````spice name=solution.sp ⏎ * Ultra‑Low‑Drift Bandgap Reference with 50 mV ripple tolerance ⏎ .param VDD_SCALE=1.0 ⏎ .te`
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：vref_nominal_mv=None(UNKNOWN)；vref_error_ppm=None(UNKNOWN)；startup_time_ns=None(UNKNOWN)；psrr_db=None(UNKNOWN)；tempco_ppm_per_c=None(UNKNOWN)
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：vref_nominal_mv=None(UNKNOWN)；vref_error_ppm=None(UNKNOWN)；startup_time_ns=None(UNKNOWN)；psrr_db=None(UNKNOWN)；tempco_ppm_per_c=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 77
   Bad syntax: .if $temp==-40


ERROR: fatal error in ngspice, exit(1)

```
### SS_hot（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 77
   Bad syntax: .if $temp==-40


ERROR: fatal error in ngspice, exit(1)

```
### FF_cold（失敗）
```

Note: No compatibility mode selected!

Error in netlist line no. 77
   Bad syntax: .if $temp==-40


ERROR: fatal error in ngspice, exit(1)

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
