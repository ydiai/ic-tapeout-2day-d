# 驗收報告 — ISS-20261224-047｜Noise-Tolerant Successive Approximation OTP Trimming Engine for Bandgap Voltage Calibration

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `max_trim_cycles` | <= | 120 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `trim_code_error_count` | <= | 0 errors | — | [None, None, None] | ❔ UNKNOWN |
| `otp_write_strobe_cycles` | <= | 16 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `throughput_calib_per_sec` | >= | 1500000 calibs_per_sec | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：max_trim_cycles=None(UNKNOWN)；trim_code_error_count=None(UNKNOWN)；otp_write_strobe_cycles=None(UNKNOWN)；throughput_calib_per_sec=None(UNKNOWN)
- 第 2 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 5251 字元）：請縮短輸出並確保以 .end 結尾
  - LLM 原始回覆診斷：5251 字元、1 個 ``` 標記、finish=length；開頭：````systemverilog name=solution.sv ⏎ // Noise-Tolerant SAR OTP Trimming Engine with Dynamic Multi-Sampling ⏎ module otp_t`
- 第 3 輪（LLM：gemini/gemini-3.6-flash）：max_trim_cycles=None(UNKNOWN)；trim_code_error_count=None(UNKNOWN)；otp_write_strobe_cycles=None(UNKNOWN)；throughput_calib_per_sec=None(UNKNOWN)

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（失敗）
```
solution.sv:58: syntax error
solution.sv:58: error: Malformed statement
solution.sv:115: syntax error
solution.sv:115: error: Malformed statement
```
### seed2（失敗）
```
solution.sv:58: syntax error
solution.sv:58: error: Malformed statement
solution.sv:115: syntax error
solution.sv:115: error: Malformed statement
```
### seed3（失敗）
```
solution.sv:58: syntax error
solution.sv:58: error: Malformed statement
solution.sv:115: syntax error
solution.sv:115: error: Malformed statement
```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
