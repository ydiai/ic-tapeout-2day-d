# 驗收報告 — ISS-20261220-019｜同步 FIFO 含 full/empty 旗標與背壓測試

- 結論：✅ **全部 spec 在最差情境下 PASS**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `data_errors` | <= | 0 count | 0.0 | [0.0, 0.0, 0.0] | ✅ PASS |
| `flag_errors` | <= | 0 count | 0.0 | [0.0, 0.0, 0.0] | ✅ PASS |
| `throughput_pct` | >= | 98 % | 99.98 | [99.98, 99.98, 99.98] | ✅ PASS |
| `read_latency_cycles` | <= | 1 cycles | 1.0 | [1.0, 1.0, 1.0] | ✅ PASS |

- 參考範例庫：digital_sync_fifo（僅示範寫法，設計與數值由解答自行完成）

## 獨立驗收（harness 的 golden testbench）
- 結論：✅ 通過｜DUT 模組 `sync_fifo`，深度 32、位寬 16｜讀取模式：暫存讀出（rd_en 後下一拍出資料）
- 檢查：逐週期資料/旗標比對（參考模型不信任 DUT 旗標）、容量邊界、滿寫/空讀被忽略、中途 reset、連續讀寫吞吐（3 組 seed）
- 吞吐（連續讀寫 2000 週期）：100%；模擬 26096 週期 × 3 seed

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.8-flash）：靜態檢查未過：tb 需有 `parameter SEED = 1;`
- 第 2 輪（LLM：gemini/gemini-3.8-flash）：data_errors=0.0(PASS)；flag_errors=0.0(PASS)；throughput_pct=99.98(PASS)；read_latency_cycles=1.0(PASS)
- 第 3 輪（LLM：gemini/gemini-3.8-flash）：data_errors=0.0(PASS)；flag_errors=0.0(PASS)；throughput_pct=99.98(PASS)；read_latency_cycles=1.0(PASS)

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT data_errors = 0
RESULT flag_errors = 0
RESULT throughput_pct = 99.980000
RESULT read_latency_cycles = 1
solution.sv:180: $finish called at 630276 (1s)

```
### seed2（ok）
```
RESULT data_errors = 0
RESULT flag_errors = 0
RESULT throughput_pct = 99.980000
RESULT read_latency_cycles = 1
solution.sv:180: $finish called at 630276 (1s)

```
### seed3（ok）
```
RESULT data_errors = 0
RESULT flag_errors = 0
RESULT throughput_pct = 99.980000
RESULT read_latency_cycles = 1
solution.sv:180: $finish called at 630276 (1s)

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
