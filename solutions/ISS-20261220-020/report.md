# 驗收報告 — ISS-20261220-020｜10-bit 100MS/s Non-Binary SAR ADC with Redundancy & Foreground CDAC Calibration

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `sndr_db` | >= | 56.0 dB | — | [] | ❔ UNKNOWN |
| `enob_bit` | >= | 9.0 bit | — | [] | ❔ UNKNOWN |
| `sfdr_dbc` | >= | 65.0 dBc | — | [] | ❔ UNKNOWN |
| `cal_cycles_num` | <= | 2048 cycles | — | [] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有程式碼區塊
- 第 2 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有程式碼區塊
- 第 3 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有程式碼區塊

## 最後一輪的靜態檢查問題
- 沒有程式碼區塊

## 檔案

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
