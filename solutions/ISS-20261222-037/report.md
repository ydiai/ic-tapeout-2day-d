# 驗收報告 — ISS-20261222-037｜Discrete-Time Phase-Domain Behavioral Model for Type-II PLL Phase Noise and Lock Time Co-Optimization

- 結論：❌ **未通過驗收**（2 輪；工具 `python3`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `integrated_jitter_rms_fs` | <= | 350 fs | 427.22 | [427.22, 427.22, 427.22] | ❌ FAIL |
| `lock_time_us` | <= | 1.2 us | 490.0 | [490.0, 490.0, 484.43] | ❌ FAIL |
| `reference_spur_dbc` | <= | -65 dBc | -101.63 | [-101.63, -101.63, -101.63] | ✅ PASS |
| `phase_margin_deg` | between | [52, 68] deg | 9.53 | [9.53, 9.53, 9.53] | ❌ FAIL |

- 參考範例庫：mixed_sar_adc_sndr（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：integrated_jitter_rms_fs=427.22(FAIL)；lock_time_us=490.0(FAIL)；reference_spur_dbc=-101.63(PASS)；phase_margin_deg=9.53(FAIL)
- 第 2 輪：額度不足：solve 今日（UTC 2026-12-22）額度 100000 tokens 不足（已用 100158，本次預估 8431）

## 檔案
- `solution.py`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT integrated_jitter_rms_fs = 427.22
RESULT lock_time_us = 490.0000
RESULT reference_spur_dbc = -101.63
RESULT phase_margin_deg = 9.53

```
### seed2（ok）
```
RESULT integrated_jitter_rms_fs = 427.22
RESULT lock_time_us = 490.0000
RESULT reference_spur_dbc = -101.63
RESULT phase_margin_deg = 9.53

```
### seed3（ok）
```
RESULT integrated_jitter_rms_fs = 427.22
RESULT lock_time_us = 484.4300
RESULT reference_spur_dbc = -101.63
RESULT phase_margin_deg = 9.53

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
