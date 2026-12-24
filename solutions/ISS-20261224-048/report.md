# 驗收報告 — ISS-20261224-048｜10-bit 100MS/s Non-Binary SAR ADC System Model with On-Chip Digital Calibration

- 結論：❌ **未通過驗收**（3 輪；工具 `python3`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `sndr_db` | >= | 56.0 dB | 36.18808154248258 | [36.21767015710871, 36.18808154248258, 36.24279060405836] | ❌ FAIL |
| `enob_bits` | >= | 9.0 bits | 5.718950422339299 | [5.723865474602776, 5.718950422339299, 5.728038306321987] | ❌ FAIL |
| `calib_convergence_cycles` | <= | 8000 cycles | 6000.0 | [6000.0, 6000.0, 6000.0] | ✅ PASS |
| `power_budget_mw` | <= | 1.2 mW | 0.5400154376257145 | [0.5400154376257145, 0.5400151350645779, 0.5400114450263505] | ✅ PASS |

- 參考範例庫：mixed_sar_adc_sndr（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：sndr_db=36.18808154248258(FAIL)；enob_bits=5.718950422339299(FAIL)；calib_convergence_cycles=6000.0(PASS)；power_budget_mw=0.5400154376257145(PASS)
- 第 2 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 1456 字元）：請縮短輸出並確保以 .end 結尾
  - LLM 原始回覆診斷：1456 字元、1 個 ``` 標記、finish=length；開頭：`本設計採用 **Non-Binary SAR ADC 行為模型與最小平方 (Least-Squares, LS) 數位權重提取校正演算法**。 ⏎ 1. **電容 CDAC 與冗餘設計**：採用 12-bit 非二進位 (radix ~ 1`
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：sndr_db=None(UNKNOWN)；enob_bits=None(UNKNOWN)；calib_convergence_cycles=None(UNKNOWN)；power_budget_mw=None(UNKNOWN)

## 檔案
- `solution.py`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT sndr_db = 36.21767015710871
RESULT enob_bits = 5.723865474602776
RESULT calib_convergence_cycles = 6000
RESULT power_budget_mw = 0.5400154376257145
```
### seed2（ok）
```
RESULT sndr_db = 36.18808154248258
RESULT enob_bits = 5.718950422339299
RESULT calib_convergence_cycles = 6000
RESULT power_budget_mw = 0.5400151350645779
```
### seed3（ok）
```
RESULT sndr_db = 36.24279060405836
RESULT enob_bits = 5.728038306321987
RESULT calib_convergence_cycles = 6000
RESULT power_budget_mw = 0.5400114450263505
```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
