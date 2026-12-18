# 驗收報告 — ISS-20261218-006｜二階 Sallen-Key 巴特沃斯低通濾波器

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
14239e+01
pk                  =  6.372714e+01 at=  1.023293e+01
g100k               =  -1.607286e+01
RESULT f3db_khz = 0.0141424
RESULT passband_gain_db = 63.9271
RESULT peaking_db = -0.2
RESULT atten_100khz_db = 80
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Warning: singular matrix:  check node n1

Note: Starting dynamic gmin stepping
Warning: singular matrix:  check node n1

Warning: Dynamic gmin stepping failed
Note: Starting true gmin stepping
Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: True gmin stepping failed
Note: Starting source stepping
Warning: source stepping failed
Note: Transient op started
Note: Transient op finished successfully

```
### SS_hot（失敗）
```
14239e+01
pk                  =  6.372714e+01 at=  1.023293e+01
g100k               =  -1.607286e+01
RESULT f3db_khz = 0.0141424
RESULT passband_gain_db = 63.9271
RESULT peaking_db = -0.2
RESULT atten_100khz_db = 80
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Warning: singular matrix:  check node n1

Note: Starting dynamic gmin stepping
Warning: singular matrix:  check node n1

Warning: Dynamic gmin stepping failed
Note: Starting true gmin stepping
Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: True gmin stepping failed
Note: Starting source stepping
Warning: source stepping failed
Note: Transient op started
Note: Transient op finished successfully

```
### FF_cold（失敗）
```
14239e+01
pk                  =  6.372714e+01 at=  1.023293e+01
g100k               =  -1.607286e+01
RESULT f3db_khz = 0.0141424
RESULT passband_gain_db = 63.9271
RESULT peaking_db = -0.2
RESULT atten_100khz_db = 80
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver
Warning: singular matrix:  check node n1

Note: Starting dynamic gmin stepping
Warning: singular matrix:  check node n1

Warning: Dynamic gmin stepping failed
Note: Starting true gmin stepping
Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: singular matrix:  check node n1

Warning: True gmin stepping failed
Note: Starting source stepping
Warning: source stepping failed
Note: Transient op started
Note: Transient op finished successfully

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
