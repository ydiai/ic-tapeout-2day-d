# Lint Report（Verilator --lint-only -Wall）

- 最終使用的 RTL：**參考 RTL（LLM 版本未通過，fallback）**
- errors: 0，warnings: 0（無）

## 嘗試紀錄
- attempt 1: lint errors=1 warnings=1；黃金 TB=FAIL {}
- attempt 1 失敗原因：                : ... note: In instance 'sar_ctrl' ⏎    23 |     reg       settle_tick;       ⏎       |               ^~~~~~~~~~~ ⏎                        ... For warning description see https://verilator.org/warn/UNUSEDSIGNAL?v=5.020 ⏎                        ... Use "/* verilator lint_off UNUSEDSIGNAL */" and lint_on around source to disable this message. ⏎ %Error: Exiting due to 1 warning(s) ⏎  ⏎ lint 有 error
- attempt 2: lint errors=1 warnings=3；黃金 TB=FAIL {}
- attempt 2 失敗原因：nal unoptimizable: Circular combinational logic: 'sar_ctrl.bit_ptr' ⏎    20 |     reg [2:0] bit_ptr;            ⏎       |               ^~~~~~~ ⏎                     sar_ctrl.v:20:15:      Example path: sar_ctrl.bit_ptr ⏎                     sar_ctrl.v:33:5:      Example path: ALWAYS ⏎                     sar_ctrl.v:20:15:      Example path: sar_ctrl.bit_ptr ⏎ %Error: Exiting due to 3 warning(s) ⏎  ⏎ lint 有 error
- attempt 3: lint errors=0 warnings=0；黃金 TB=FAIL {'codes_tested': 257, 'mismatches': 256, 'latency_cycles': 11}
- attempt 3 失敗原因：CH vin=246 result=248 ⏎ MISMATCH vin=247 result=248 ⏎ MISMATCH vin=248 result=252 ⏎ MISMATCH vin=249 result=252 ⏎ MISMATCH vin=250 result=252 ⏎ MISMATCH vin=251 result=252 ⏎ MISMATCH vin=252 result=254 ⏎ MISMATCH vin=253 result=254 ⏎ MISMATCH vin=254 result=255 ⏎ MISMATCH vin=200 result=224 ⏎ RESULT codes_tested = 257 ⏎ RESULT mismatches = 256 ⏎ RESULT latency_cycles = 11 ⏎ tb_golden.sv:40: $finish called at 33520000 (1ps)

## 原始輸出
```
(無輸出＝乾淨)
```
