# 驗收報告 — ISS-20261219-008｜二階 Sallen-Key 巴特沃斯低通濾波器

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `f3db_khz` | between | [9.5, 10.5] kHz | — | [None, None, None] | ❔ UNKNOWN |
| `passband_gain_db` | between | [3.5, 4.5] dB | — | [None, None, None] | ❔ UNKNOWN |
| `peaking_db` | <= | 0.5 dB | — | [None, None, None] | ❔ UNKNOWN |
| `atten_100khz_db` | >= | 38 dB | — | [None, None, None] | ❔ UNKNOWN |

## 嘗試紀錄
- 第 1 輪：f3db_khz=None(UNKNOWN)；passband_gain_db=None(UNKNOWN)；peaking_db=None(UNKNOWN)；atten_100khz_db=None(UNKNOWN)
- 第 2 輪：f3db_khz=None(UNKNOWN)；passband_gain_db=None(UNKNOWN)；peaking_db=None(UNKNOWN)；atten_100khz_db=None(UNKNOWN)
- 第 3 輪：f3db_khz=None(UNKNOWN)；passband_gain_db=None(UNKNOWN)；peaking_db=None(UNKNOWN)；atten_100khz_db=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz f3db, 3.5‑4.5 db gain, ≥38 db @100 khz

Doing analysis at TEMP = 27.000000 and TNOM = 27.000000


No. of Data Rows : 601
g_low               =  -5.616532e+00
 meas ac f3 when vdb(out)=-8.62683 cross=last failed!

g_pk                =  -4.651671e+00 at=  8.912509e+03
g_100k              =  5.147422e+00
RESULT f3db_khz = 
RESULT passband_gain_db = -5.61653
RESULT peaking_db = 0.964861
RESULT atten_100khz_db = -10.764
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Note: vin: has no value, DC 0 assumed

Error: measure  f3  when(WHEN) : out of interval
Warning from checkvalid: vector f3 is not available or has zero length.
Error: RHS "f3/1000" invalid
Error: &f3db_khz: no such variable.

```
### SS_hot（失敗）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz f3db, 3.5‑4.5 db gain, ≥38 db @100 khz

Doing analysis at TEMP = 125.000000 and TNOM = 27.000000


No. of Data Rows : 601
g_low               =  -5.616532e+00
 meas ac f3 when vdb(out)=-8.62683 cross=last failed!

g_pk                =  -4.651671e+00 at=  8.912509e+03
g_100k              =  5.147422e+00
RESULT f3db_khz = 
RESULT passband_gain_db = -5.61653
RESULT peaking_db = 0.964861
RESULT atten_100khz_db = -10.764
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Note: vin: has no value, DC 0 assumed

Error: measure  f3  when(WHEN) : out of interval
Warning from checkvalid: vector f3 is not available or has zero length.
Error: RHS "f3/1000" invalid
Error: &f3db_khz: no such variable.

```
### FF_cold（失敗）
```

Note: No compatibility mode selected!


Circuit: * 2nd‑order sallen‑key butterworth lpf, 10 khz f3db, 3.5‑4.5 db gain, ≥38 db @100 khz

Doing analysis at TEMP = -40.000000 and TNOM = 27.000000


No. of Data Rows : 601
g_low               =  -5.616532e+00
 meas ac f3 when vdb(out)=-8.62683 cross=last failed!

g_pk                =  -4.651671e+00 at=  8.912509e+03
g_100k              =  5.147422e+00
RESULT f3db_khz = 
RESULT passband_gain_db = -5.61653
RESULT peaking_db = 0.964861
RESULT atten_100khz_db = -10.764
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Note: vin: has no value, DC 0 assumed

Error: measure  f3  when(WHEN) : out of interval
Warning from checkvalid: vector f3 is not available or has zero length.
Error: RHS "f3/1000" invalid
Error: &f3db_khz: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
