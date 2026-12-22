# 驗收報告 — ISS-20261222-036｜Type-II Charge-Pump PLL Jitter Budget for 3.2 GHz AI Accelerator Clock

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `lock_time_cycles` | <= | 1000 cycles | — | [None, None, None] | ❔ UNKNOWN |
| `output_period_jitter_ps` | <= | 15 ps | — | [None, None, None] | ❔ UNKNOWN |
| `cp_current_mismatch_pct` | <= | 2 percent | — | [None, None, None] | ❔ UNKNOWN |
| `vco_kvco_error_ppm` | <= | 500 ppm | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：tb 需有 `parameter SEED = 1;`
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：靜態檢查未過：tb 需有 `parameter SEED = 1;`
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：lock_time_cycles=None(UNKNOWN)；output_period_jitter_ps=None(UNKNOWN)；cp_current_mismatch_pct=None(UNKNOWN)；vco_kvco_error_ppm=None(UNKNOWN)

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（失敗）
```
xplicit lifetime in this context.
solution.sv:112: syntax error
solution.sv:112: Syntax in assignment statement l-value.
solution.sv:133: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:134: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:135: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:139: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:226: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:238: syntax error
solution.sv:238: Syntax in assignment statement l-value.
solution.sv:239: syntax error
solution.sv:239: Syntax in assignment statement l-value.

```
### seed2（失敗）
```
xplicit lifetime in this context.
solution.sv:112: syntax error
solution.sv:112: Syntax in assignment statement l-value.
solution.sv:133: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:134: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:135: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:139: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:226: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:238: syntax error
solution.sv:238: Syntax in assignment statement l-value.
solution.sv:239: syntax error
solution.sv:239: Syntax in assignment statement l-value.

```
### seed3（失敗）
```
xplicit lifetime in this context.
solution.sv:112: syntax error
solution.sv:112: Syntax in assignment statement l-value.
solution.sv:133: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:134: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:135: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:139: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:226: warning: Static variable initialization requires explicit lifetime in this context.
solution.sv:238: syntax error
solution.sv:238: Syntax in assignment statement l-value.
solution.sv:239: syntax error
solution.sv:239: Syntax in assignment statement l-value.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
