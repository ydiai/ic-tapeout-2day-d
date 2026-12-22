# 驗收報告 — ISS-20261222-037-r1｜Discrete-Time Phase-Domain Behavioral Model for Type-II PLL Phase Noise and Lock Time Co-Optimization

- 結論：❌ **未通過驗收**（3 輪；工具 `python3`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `integrated_jitter_rms_fs` | <= | 350 fs | 4978.54 | [4978.54, 4961.01, 4975.04] | ❌ FAIL |
| `lock_time_us` | <= | 1.2 us | 0.87 | [0.84, 0.86, 0.87] | ✅ PASS |
| `reference_spur_dbc` | <= | -65 dBc | -83.46 | [-83.46, -83.46, -83.46] | ✅ PASS |
| `phase_margin_deg` | between | [52, 68] deg | 13.73 | [13.73, 13.73, 13.73] | ❌ FAIL |

- 參考範例庫：mixed_sar_adc_sndr（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：integrated_jitter_rms_fs=4978.54(FAIL)；lock_time_us=0.87(PASS)；reference_spur_dbc=-83.46(PASS)；phase_margin_deg=13.73(FAIL)
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：integrated_jitter_rms_fs=4978.54(FAIL)；lock_time_us=0.87(PASS)；reference_spur_dbc=-83.46(PASS)；phase_margin_deg=13.73(FAIL)
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：integrated_jitter_rms_fs=4978.54(FAIL)；lock_time_us=0.87(PASS)；reference_spur_dbc=-83.46(PASS)；phase_margin_deg=13.73(FAIL)

## 檔案
- `solution.py`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT integrated_jitter_rms_fs = 4978.54
RESULT lock_time_us = 0.840
RESULT reference_spur_dbc = -83.46
RESULT phase_margin_deg = 13.73

```
### seed2（ok）
```
RESULT integrated_jitter_rms_fs = 4961.01
RESULT lock_time_us = 0.860
RESULT reference_spur_dbc = -83.46
RESULT phase_margin_deg = 13.73

```
### seed3（ok）
```
RESULT integrated_jitter_rms_fs = 4975.04
RESULT lock_time_us = 0.870
RESULT reference_spur_dbc = -83.46
RESULT phase_margin_deg = 13.73

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
