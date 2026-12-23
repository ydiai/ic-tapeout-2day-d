# 驗收報告 — ISS-20261223-043｜Glitch-Free Clock Mux with DVFS Handshake

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `glitch_width_max_ns` | <= | 0.1 ns | — | [] | ❔ UNKNOWN |
| `runt_pulse_count` | between | [-0.01, 0.01] count | — | [] | ❔ UNKNOWN |
| `sync_stages` | >= | 2 stages | — | [] | ❔ UNKNOWN |
| `switch_lock_cycles_max` | <= | 8 cycles | — | [] | ❔ UNKNOWN |
| `output_freq_error_ppm` | <= | 100 ppm | — | [] | ❔ UNKNOWN |

- 參考範例庫：digital_sync_fifo（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：RESULT 輸出含數字常數（硬寫答案）
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：RESULT 輸出含數字常數（硬寫答案）
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：RESULT 輸出含數字常數（硬寫答案）

## 最後一輪的靜態檢查問題
- RESULT 輸出含數字常數（硬寫答案）

## 檔案
- `design.sv`
- `tb.sv`

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
