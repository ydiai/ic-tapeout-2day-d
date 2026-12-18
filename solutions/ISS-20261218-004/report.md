# 驗收報告 — ISS-20261218-004｜二階 Sallen-Key 巴特沃斯低通濾波器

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
o length.
Error: RHS "gain_dc - 3.0103" invalid
Error: &tgt3db: no such variable.

Error: measure  f3db_khz  find(FIND) : bad syntax of WHEN
Warning from checkvalid: vector f3db_khz is not available or has zero length.
Error: RHS "f3db_khz/1e3" invalid
Warning from checkvalid: vector inf is not available or has zero length.
Error: RHS " -inf" invalid
Warning from checkvalid: vector pk_max is not available or has zero length.
Error: RHS "pk_max - gain_dc" invalid

Error: measure  att_100khz_db  find(AT) : out of interval
Warning from checkvalid: vector gain_dc is not available or has zero length.
Error: RHS "gain_dc - att_100khz_db" invalid
Error: &f3db_khz: no such variable.
Error: &gain_dc: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz_db: no such variable.

```
### SS_hot（失敗）
```
o length.
Error: RHS "gain_dc - 3.0103" invalid
Error: &tgt3db: no such variable.

Error: measure  f3db_khz  find(FIND) : bad syntax of WHEN
Warning from checkvalid: vector f3db_khz is not available or has zero length.
Error: RHS "f3db_khz/1e3" invalid
Warning from checkvalid: vector inf is not available or has zero length.
Error: RHS " -inf" invalid
Warning from checkvalid: vector pk_max is not available or has zero length.
Error: RHS "pk_max - gain_dc" invalid

Error: measure  att_100khz_db  find(AT) : out of interval
Warning from checkvalid: vector gain_dc is not available or has zero length.
Error: RHS "gain_dc - att_100khz_db" invalid
Error: &f3db_khz: no such variable.
Error: &gain_dc: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz_db: no such variable.

```
### FF_cold（失敗）
```
o length.
Error: RHS "gain_dc - 3.0103" invalid
Error: &tgt3db: no such variable.

Error: measure  f3db_khz  find(FIND) : bad syntax of WHEN
Warning from checkvalid: vector f3db_khz is not available or has zero length.
Error: RHS "f3db_khz/1e3" invalid
Warning from checkvalid: vector inf is not available or has zero length.
Error: RHS " -inf" invalid
Warning from checkvalid: vector pk_max is not available or has zero length.
Error: RHS "pk_max - gain_dc" invalid

Error: measure  att_100khz_db  find(AT) : out of interval
Warning from checkvalid: vector gain_dc is not available or has zero length.
Error: RHS "gain_dc - att_100khz_db" invalid
Error: &f3db_khz: no such variable.
Error: &gain_dc: no such variable.
Error: &peaking_db: no such variable.
Error: &atten_100khz_db: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
