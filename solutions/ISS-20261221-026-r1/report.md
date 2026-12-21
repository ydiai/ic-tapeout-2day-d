# 驗收報告 — ISS-20261221-026-r1｜2.4 GHz Down-Conversion Gilbert Cell Active Mixer Design

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `rf_freq_ghz` | >= | 2.4 GHz | — | [] | ❔ UNKNOWN |
| `lo_freq_ghz` | >= | 2.3 GHz | — | [] | ❔ UNKNOWN |
| `conversion_gain_db` | >= | 10.0 dB | — | [] | ❔ UNKNOWN |
| `iip3_dbm` | >= | 0.0 dBm | — | [] | ❔ UNKNOWN |
| `noise_figure_db` | <= | 12.0 dB | — | [] | ❔ UNKNOWN |
| `power_mw` | <= | 15.0 mW | — | [] | ❔ UNKNOWN |

- 參考範例庫：rf_lc_bandpass, rf_colpitts_bjt（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：第 56 行 VDD_SCALE 必須放在大括號內，例如 DC {1.8*VDD_SCALE}（ngspice 不接受裸露的 1.8*VDD_SCALE）；`let rf_freq_ghz = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到（頻率：對輸出做 tran 後用 meas 量相鄰上升緣時間差取倒數，或 `fft` 找峰值頻率；輸入源頻率若是設計參數，也要由量測結果反算，不能直接填）；`let lo_freq_ghz = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到（LO 頻率同理：量 LO 節點的週期；不能把 .param 的值直接當結果）；`let iip3_dbm = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到（IIP3：雙音 tran → `fft` 取基頻與 2f1-f2 的幅度，IIP3 = Pin + (P_fund − P_im3)/2；或兩個不同輸入功率下量測 P_fund 與 P_im3 外插）；`let noise_figure_db = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到（NF：`.noise` 分析取輸出雜訊與增益，NF = 10·log10(總輸出雜訊 / 僅來自訊號源電阻的輸出雜訊)；ngspice 的 `noise` 向量可用 `print onoise_total`）
- 第 2 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有可用的程式碼區塊：請只輸出一個 ```spice name=solution.sp 區塊（你的回覆開頭是：= 6.36 \text{ (16 dB)}$. ⏎ This easily satisfies `conversion_gain_db >= 10.0 dB`）
  - LLM 原始回覆診斷：297 字元、0 個 ``` 標記；開頭：`= 6.36 \text{ (16 dB)}$. ⏎ This easily satisfies `conversion_gain_db >= 10.0 dB`. ⏎  ⏎ Let's check Noise Figure: ⏎ Using`
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：元件名稱重複（SPICE 不分大小寫、同一範圍不可重複，請改名如 RLp/RLn）：rsrc_lo（第 14 行與第 15 行）

## 最後一輪的靜態檢查問題
- 元件名稱重複（SPICE 不分大小寫、同一範圍不可重複，請改名如 RLp/RLn）：rsrc_lo（第 14 行與第 15 行）

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
