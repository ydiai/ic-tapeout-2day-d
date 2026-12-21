# 驗收報告 — ISS-20261222-029｜Async FIFO with Gray-Code Pointers across Dual Clock Domains

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `write_clock_freq_mhz` | <= | 300 MHz | — | [] | ❔ UNKNOWN |
| `read_clock_freq_mhz` | <= | 250 MHz | — | [] | ❔ UNKNOWN |
| `fifo_depth_entries` | between | [48, 80] entries | — | [] | ❔ UNKNOWN |
| `gray_sync_stages_cnt` | >= | 2 stages | — | [] | ❔ UNKNOWN |
| `empty_full_margin_percent` | <= | 5 % | — | [] | ❔ UNKNOWN |
| `mtbf_hours` | >= | 1000 hours | — | [] | ❔ UNKNOWN |

- 參考範例庫：digital_sync_fifo（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 8628 字元）：請縮短輸出並確保以 .end 結尾
  - LLM 原始回覆診斷：8628 字元、1 個 ``` 標記、finish=length；開頭：````systemverilog name=solution.sv ⏎ // Async FIFO (64‑entry, 32‑bit) with 2‑stage Gray‑code pointer synchronizers. ⏎ // `
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：RESULT 輸出含數字常數（硬寫答案）
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：RESULT 輸出含數字常數（硬寫答案）

## 最後一輪的靜態檢查問題
- RESULT 輸出含數字常數（硬寫答案）

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
