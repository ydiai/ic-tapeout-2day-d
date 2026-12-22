# 驗收報告 — ISS-20261222-038｜Type-II Charge-Pump PLL Jitter Budget Co-Optimization

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `output_jitter_rms_ps` | <= | 1.5 ps | — | [] | ❔ UNKNOWN |
| `lock_time_cycles` | <= | 500 cycles | — | [] | ❔ UNKNOWN |
| `cp_current_mismatch_pct` | <= | 2.0 % | — | [] | ❔ UNKNOWN |
| `vco_kvco_var_pct` | <= | 20.0 % | — | [] | ❔ UNKNOWN |

- 參考範例庫：mixed_cdac_msb, mixed_sample_hold（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：第 31 行 VDD_SCALE 必須放在大括號內，例如 DC {1.8*VDD_SCALE}（ngspice 不接受裸露的 1.8*VDD_SCALE）
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：`let vco_kvco_var_pct = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到；第 11 行 .model 的類型 `va` 無效：BJT 要寫 NPN/PNP、MOS 寫 NMOS/PMOS、二極體寫 D（例：`.model QN NPN (IS=1e-15 BF=150)`；寫成 `.model npn bjt` 會讓電晶體沒有被正確建模）
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：元件名稱重複（SPICE 不分大小寫、同一範圍不可重複，請改名如 RLp/RLn）：vrefccccc（第 107 行與第 110 行）、vrefddddd（第 108 行與第 111 行）、vrefeeeee（第 109 行與第 112 行）、vrefccccc（第 107 行與第 113 行）、vrefddddd（第 108 行與第 114 行）、vrefeeeee（第 109 行與第 115 行）

## 最後一輪的靜態檢查問題
- 元件名稱重複（SPICE 不分大小寫、同一範圍不可重複，請改名如 RLp/RLn）：vrefccccc（第 107 行與第 110 行）、vrefddddd（第 108 行與第 111 行）、vrefeeeee（第 109 行與第 112 行）、vrefccccc（第 107 行與第 113 行）、vrefddddd（第 108 行與第 114 行）、vrefeeeee（第 109 行與第 115 行）

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
