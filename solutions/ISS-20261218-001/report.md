# 驗收報告 — ISS-20261218-001｜二階 Sallen-Key 巴特沃斯低通濾波器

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
allen‑key butterworth low‑pass filter targeting 10 khz 3 db point

Doing analysis at TEMP = 27.000000 and TNOM = 27.000000


No. of Data Rows : 100

  Measurements for AC Analysis

peaking_db          =   failed
atten_100khz        =   failed

RESULT f3db = 
RESULT passband_gain_db = 
RESULT peaking_db = 
RESULT atten_100khz_db = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Error: no such vector as mag(v(out)).

Error: measure  f3db  find(AT) : out of interval
 .meas ac f3db find v(out) when mag(v(out))=0.7071 failed!


Error: measure  peak  max(TRIG) : bad syntax. equal sign missing ?
 .meas ac peak max mag(v(out)) when freq < failed!

Error: &f3db: no such variable.
Error: &peak: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz: no such variable.

```
### SS_hot（失敗）
```
llen‑key butterworth low‑pass filter targeting 10 khz 3 db point

Doing analysis at TEMP = 125.000000 and TNOM = 27.000000


No. of Data Rows : 100

  Measurements for AC Analysis

peaking_db          =   failed
atten_100khz        =   failed

RESULT f3db = 
RESULT passband_gain_db = 
RESULT peaking_db = 
RESULT atten_100khz_db = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Error: no such vector as mag(v(out)).

Error: measure  f3db  find(AT) : out of interval
 .meas ac f3db find v(out) when mag(v(out))=0.7071 failed!


Error: measure  peak  max(TRIG) : bad syntax. equal sign missing ?
 .meas ac peak max mag(v(out)) when freq < failed!

Error: &f3db: no such variable.
Error: &peak: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz: no such variable.

```
### FF_cold（失敗）
```
llen‑key butterworth low‑pass filter targeting 10 khz 3 db point

Doing analysis at TEMP = -40.000000 and TNOM = 27.000000


No. of Data Rows : 100

  Measurements for AC Analysis

peaking_db          =   failed
atten_100khz        =   failed

RESULT f3db = 
RESULT passband_gain_db = 
RESULT peaking_db = 
RESULT atten_100khz_db = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Error: no such vector as mag(v(out)).

Error: measure  f3db  find(AT) : out of interval
 .meas ac f3db find v(out) when mag(v(out))=0.7071 failed!


Error: measure  peak  max(TRIG) : bad syntax. equal sign missing ?
 .meas ac peak max mag(v(out)) when freq < failed!

Error: &f3db: no such variable.
Error: &peak: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
