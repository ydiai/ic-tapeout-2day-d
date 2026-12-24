# 驗收報告 — ISS-20261224-049｜Mixed-Signal DLL-Based Clock Deskew with Jitter Budget

- 結論：❌ **未通過驗收**（3 輪；工具 `python3`；情境 seed1, seed2, seed3）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `max_inter_block_skew_ps` | <= | 25 ps | 952.0824 | [951.1625, 952.0824, 951.9364] | ❌ FAIL |
| `output_jitter_rms_ps` | <= | 3.5 ps | 228404.2294 | [228384.3963, 228380.7903, 228404.2294] | ❌ FAIL |
| `lock_time_cycles` | <= | 512 cycles | 1500.0 | [1500.0, 1500.0, 1500.0] | ❌ FAIL |
| `static_phase_offset_ps` | between | [-10, 10] ps | 0.0 | [0.0, 0.0, 0.0] | ✅ PASS |
| `supply_rejection_db` | >= | 40 db | 84.7363 | [84.7363, 84.8667, 84.8163] | ✅ PASS |

- 參考範例庫：mixed_sar_adc_sndr（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：max_inter_block_skew_ps=None(UNKNOWN)；output_jitter_rms_ps=None(UNKNOWN)；lock_time_cycles=None(UNKNOWN)；static_phase_offset_ps=None(UNKNOWN)；supply_rejection_db=None(UNKNOWN)
  - 有指標量不到（UNKNOWN），第一個情境的輸出末行：`seed1: TIMEOUT after 90s`
- 第 2 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：max_inter_block_skew_ps=None(UNKNOWN)；output_jitter_rms_ps=None(UNKNOWN)；lock_time_cycles=None(UNKNOWN)；static_phase_offset_ps=None(UNKNOWN)；supply_rejection_db=None(UNKNOWN)
  - 有指標量不到（UNKNOWN），第一個情境的輸出末行：`seed1: TIMEOUT after 90s`
- 第 3 輪（LLM：nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b）：max_inter_block_skew_ps=952.0824(FAIL)；output_jitter_rms_ps=228404.2294(FAIL)；lock_time_cycles=1500.0(FAIL)；static_phase_offset_ps=0.0(PASS)；supply_rejection_db=84.7363(PASS)

## 檔案
- `solution.py`

## 各情境工具輸出（末段）
### seed1（ok）
```
RESULT max_inter_block_skew_ps = 951.1625
RESULT output_jitter_rms_ps = 228384.3963
RESULT lock_time_cycles = 1500
RESULT static_phase_offset_ps = 0.0000
RESULT supply_rejection_db = 84.7363
```
### seed2（ok）
```
RESULT max_inter_block_skew_ps = 952.0824
RESULT output_jitter_rms_ps = 228380.7903
RESULT lock_time_cycles = 1500
RESULT static_phase_offset_ps = 0.0000
RESULT supply_rejection_db = 84.8667
```
### seed3（ok）
```
RESULT max_inter_block_skew_ps = 951.9364
RESULT output_jitter_rms_ps = 228404.2294
RESULT lock_time_cycles = 1500
RESULT static_phase_offset_ps = 0.0000
RESULT supply_rejection_db = 84.8163
```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
