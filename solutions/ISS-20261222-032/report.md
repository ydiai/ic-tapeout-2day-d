# 驗收報告 — ISS-20261222-032｜Multi‑Domain Type‑II Charge‑Pump PLL for 3.2 GHz AI Accelerator with Adaptive Jitter Allocation

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `ref_noise_dbm_hz` | <= | -150 dBm/Hz | — | [None, None, None] | ❔ UNKNOWN |
| `cp_mismatch_ppm` | <= | 30 ppm | — | [None, None, None] | ❔ UNKNOWN |
| `vco_phase_noise_db` | between | [-100, -95] dBc/Hz | — | [None, None, None] | ❔ UNKNOWN |
| `lock_time_ns` | <= | 2 ns | — | [None, None, None] | ❔ UNKNOWN |
| `jitter_rms_ps` | <= | 45 ps | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：靜態檢查未過：tb 需有 `parameter SEED = 1;`
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：ref_noise_dbm_hz=None(UNKNOWN)；cp_mismatch_ppm=None(UNKNOWN)；vco_phase_noise_db=None(UNKNOWN)；lock_time_ns=None(UNKNOWN)；jitter_rms_ps=None(UNKNOWN)
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：ref_noise_dbm_hz=None(UNKNOWN)；cp_mismatch_ppm=None(UNKNOWN)；vco_phase_noise_db=None(UNKNOWN)；lock_time_ns=None(UNKNOWN)；jitter_rms_ps=None(UNKNOWN)

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（失敗）
```
ERROR: solution.sv:31: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:33: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:35: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:37: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:39: $urandom's seed must be an integer/time variable or a register.

```
### seed2（失敗）
```
ERROR: solution.sv:31: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:33: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:35: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:37: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:39: $urandom's seed must be an integer/time variable or a register.

```
### seed3（失敗）
```
ERROR: solution.sv:31: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:33: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:35: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:37: $urandom's seed must be an integer/time variable or a register.
ERROR: solution.sv:39: $urandom's seed must be an integer/time variable or a register.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
