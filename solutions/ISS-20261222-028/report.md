# 驗收報告 — ISS-20261222-028｜Type-II Charge-Pump PLL Jitter Budget for 2.5 GHz AI Accelerator Clock

- 結論：❌ **未通過驗收**（3 輪；工具 `iverilog`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `lock_time_ns` | <= | 1000 ns | 1940.665708 | [1940.665708, 1940.665708, 1940.665708] | ❌ FAIL |
| `ref_noise_db_per_hz` | <= | -150 dBc/Hz | -159.946 | [-159.946, -159.946, -159.946] | ✅ PASS |
| `cp_mismatch_ppm` | <= | 30 ppm | 16.323216 | [16.323216, 16.323216, 16.323216] | ✅ PASS |
| `vco_phase_noise_db_per_hz` | between | [-115, -105] dBc/Hz | -114.5702 | [-114.5702, -114.5702, -114.5702] | ✅ PASS |
| `jitter_rms_fs` | <= | 150 fs | 0.010731 | [0.010731, 0.010731, 0.010731] | ✅ PASS |

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：lock_time_ns=None(UNKNOWN)；ref_noise_db_per_hz=None(UNKNOWN)；cp_mismatch_ppm=None(UNKNOWN)；vco_phase_noise_db_per_hz=None(UNKNOWN)；jitter_rms_fs=None(UNKNOWN)
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：lock_time_ns=None(UNKNOWN)；ref_noise_db_per_hz=None(UNKNOWN)；cp_mismatch_ppm=None(UNKNOWN)；vco_phase_noise_db_per_hz=None(UNKNOWN)；jitter_rms_fs=None(UNKNOWN)
- 第 3 輪（LLM：groq/openai/gpt-oss-120b）：lock_time_ns=1940.665708(FAIL)；ref_noise_db_per_hz=-159.946(PASS)；cp_mismatch_ppm=16.323216(PASS)；vco_phase_noise_db_per_hz=-114.5702(PASS)；jitter_rms_fs=0.010731(PASS)

## 檔案
- `solution.sv`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT lock_time_ns = 1940.665708
RESULT ref_noise_db_per_hz = -159.946000
RESULT cp_mismatch_ppm = 16.323216
RESULT vco_phase_noise_db_per_hz = -114.570200
RESULT jitter_rms_fs = 0.010731
solution.sv:106: $finish called at 0 (1s)

```
### seed2（ok）
```
RESULT lock_time_ns = 1940.665708
RESULT ref_noise_db_per_hz = -159.946000
RESULT cp_mismatch_ppm = 16.323216
RESULT vco_phase_noise_db_per_hz = -114.570200
RESULT jitter_rms_fs = 0.010731
solution.sv:106: $finish called at 0 (1s)

```
### seed3（ok）
```
RESULT lock_time_ns = 1940.665708
RESULT ref_noise_db_per_hz = -159.946000
RESULT cp_mismatch_ppm = 16.323216
RESULT vco_phase_noise_db_per_hz = -114.570200
RESULT jitter_rms_fs = 0.010731
solution.sv:106: $finish called at 0 (1s)

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
