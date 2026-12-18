# 驗收報告 — ISS-20261218-005｜二階 Sallen-Key 巴特沃斯低通濾波器

- 結論：❌ **未通過驗收**（2 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `f3db_khz` | between | [9.5, 10.5] kHz | — | [None, None, None] | ❔ UNKNOWN |
| `passband_gain_db` | between | [3.5, 4.5] dB | — | [None, None, None] | ❔ UNKNOWN |
| `peaking_db` | <= | 0.5 dB | — | [None, None, None] | ❔ UNKNOWN |
| `atten_100khz_db` | >= | 38 dB | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪：f3db_khz=None(UNKNOWN)；passband_gain_db=None(UNKNOWN)；peaking_db=None(UNKNOWN)；atten_100khz_db=None(UNKNOWN)
- 第 2 輪：額度不足：solve 額度 40000 tokens 不足（已用 38285，本次預估 4962）

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```

Note: No compatibility mode selected!


Circuit: * sallen‑key 2nd‑order low‑pass filter for ai‑accelerator supply noise suppression

Error on line 5 or its substitute:
  vdd vdd 0 dc 1.0*vdd_scale
  unknown parameter (*) 
    Simulation interrupted due to error!

Note: No ".plot", ".print", or ".fourier" lines; no simulations run

```
### SS_hot（失敗）
```

Note: No compatibility mode selected!


Circuit: * sallen‑key 2nd‑order low‑pass filter for ai‑accelerator supply noise suppression

Error on line 5 or its substitute:
  vdd vdd 0 dc 1.0*vdd_scale
  unknown parameter (*) 
    Simulation interrupted due to error!

Note: No ".plot", ".print", or ".fourier" lines; no simulations run

```
### FF_cold（失敗）
```

Note: No compatibility mode selected!


Circuit: * sallen‑key 2nd‑order low‑pass filter for ai‑accelerator supply noise suppression

Error on line 5 or its substitute:
  vdd vdd 0 dc 1.0*vdd_scale
  unknown parameter (*) 
    Simulation interrupted due to error!

Note: No ".plot", ".print", or ".fourier" lines; no simulations run

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
