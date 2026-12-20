# 驗收報告 — ISS-20261220-016-r2｜同步 FIFO 含 full/empty 旗標與背壓測試

- 結論：❌ **未通過驗收**（2 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `data_errors` | <= | 0 count | 61124.0 | [60938.0, 60748.0, 61124.0] | ❌ FAIL |
| `flag_errors` | <= | 0 count | 24730.0 | [24730.0, 24360.0, 24591.0] | ❌ FAIL |
| `throughput_pct` | >= | 98 % | 100.0 | [100.0, 100.0, 100.0] | ✅ PASS |
| `read_latency_cycles` | <= | 1 cycles | 10.0 | [10.0, 1.0, 1.0] | ❌ FAIL |

- 參考範例庫：digital_sync_fifo（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪：data_errors=61124.0(FAIL)；flag_errors=24730.0(FAIL)；throughput_pct=100.0(PASS)；read_latency_cycles=10.0(FAIL)
- 第 2 輪：額度不足：所有 LLM 供應商皆不可用／額度用完：gemini: 今日已耗盡（gemini 額度用完：[{
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing det）；groq: 預估 8356 tokens 超過單次上限 7500，略過

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT data_errors = 60938
RESULT flag_errors = 24730
RESULT throughput_pct = 100.000000
RESULT read_latency_cycles = 10
solution.sv:126: $finish called at 402060 (1s)

```
### seed2（ok）
```
RESULT data_errors = 60748
RESULT flag_errors = 24360
RESULT throughput_pct = 100.000000
RESULT read_latency_cycles = 1
solution.sv:126: $finish called at 402042 (1s)

```
### seed3（ok）
```
RESULT data_errors = 61124
RESULT flag_errors = 24591
RESULT throughput_pct = 100.000000
RESULT read_latency_cycles = 1
solution.sv:126: $finish called at 402042 (1s)

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
