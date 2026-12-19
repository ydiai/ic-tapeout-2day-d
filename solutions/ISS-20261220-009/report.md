# 驗收報告 — ISS-20261220-009｜二階 Sallen-Key 巴特沃斯低通濾波器

- 結論：✅ **全部 spec 在最差情境下 PASS**（1 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `f3db_khz` | between | [9.5, 10.5] kHz | 9.94822 | [9.94822, 9.94822, 9.94822] | ✅ PASS |
| `passband_gain_db` | between | [3.5, 4.5] dB | 4.00606 | [4.00606, 4.00606, 4.00606] | ✅ PASS |
| `peaking_db` | <= | 0.5 dB | 0.0 | [0.0, 0.0, 0.0] | ✅ PASS |
| `atten_100khz_db` | >= | 38 dB | 40.0924 | [40.0924, 40.0924, 40.0924] | ✅ PASS |

- 參考範例庫：analog_sallen_key_lpf, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪：f3db_khz=9.94822(PASS)；passband_gain_db=4.00606(PASS)；peaking_db=0.0(PASS)；atten_100khz_db=40.0924(PASS)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（ok）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz ≈ 3 db point, 4 db passband gain

Doing analysis at TEMP = 27.000000 and TNOM = 27.000000


No. of Data Rows : 601
g0                  =  4.006064e+00
f3                  =  9.948220e+03
pk                  =  4.006064e+00 at=  1.737801e+02
g100k               =  -3.608633e+01
RESULT f3db_khz = 9.94822
RESULT passband_gain_db = 4.00606
RESULT peaking_db = 0
RESULT atten_100khz_db = 40.0924
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### SS_hot（ok）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz ≈ 3 db point, 4 db passband gain

Doing analysis at TEMP = 125.000000 and TNOM = 27.000000


No. of Data Rows : 601
g0                  =  4.006064e+00
f3                  =  9.948220e+03
pk                  =  4.006064e+00 at=  1.737801e+02
g100k               =  -3.608633e+01
RESULT f3db_khz = 9.94822
RESULT passband_gain_db = 4.00606
RESULT peaking_db = 0
RESULT atten_100khz_db = 40.0924
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```
### FF_cold（ok）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz ≈ 3 db point, 4 db passband gain

Doing analysis at TEMP = -40.000000 and TNOM = 27.000000


No. of Data Rows : 601
g0                  =  4.006064e+00
f3                  =  9.948220e+03
pk                  =  4.006064e+00 at=  1.737801e+02
g100k               =  -3.608633e+01
RESULT f3db_khz = 9.94822
RESULT passband_gain_db = 4.00606
RESULT peaking_db = 0
RESULT atten_100khz_db = 40.0924
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
