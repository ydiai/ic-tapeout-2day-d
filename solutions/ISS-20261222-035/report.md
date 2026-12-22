# 驗收報告 — ISS-20261222-035｜Bandgap Reference with Supply Ripple Rejection and Cold Start

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `vref_nominal_mv` | between | [590, 610] mV | — | [None, None, None] | ❔ UNKNOWN |
| `vref_tc_ppm_per_c` | <= | 40 ppm/C | — | [None, None, None] | ❔ UNKNOWN |
| `psrr_1mhz_db` | >= | 55 dB | — | [None, None, None] | ❔ UNKNOWN |
| `startup_time_us` | <= | 200 us | — | [None, None, None] | ❔ UNKNOWN |
| `quiescent_current_ua` | <= | 15 uA | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：analog_cs_amp, analog_ldo_behavioral（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：zhipu/glm-4.7-flash）：vref_nominal_mv=None(UNKNOWN)；vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_time_us=None(UNKNOWN)；quiescent_current_ua=None(UNKNOWN)
- 第 2 輪（LLM：zhipu/glm-4.7-flash）：vref_nominal_mv=None(UNKNOWN)；vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_time_us=None(UNKNOWN)；quiescent_current_ua=None(UNKNOWN)
- 第 3 輪（LLM：zhipu/glm-4.7-flash）：vref_nominal_mv=None(UNKNOWN)；vref_tc_ppm_per_c=None(UNKNOWN)；psrr_1mhz_db=None(UNKNOWN)；startup_time_us=None(UNKNOWN)；quiescent_current_ua=None(UNKNOWN)

## 檔案
- `bandgap_ref.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```
                               -------
vdd                                        1.8
ibias                                 0.719689
tail                                    1.0247
ptat                                  0.637055
ctat                                         0
sum                                          0
ref                                          0
out                                          0
ripple                                     1.8
vin#branch                                   0
vdd#branch                        -8.75297e-05


No. of Data Rows : 130
 meas ac psrr_1mhz find vdb(out) at=1meg failed!

RESULT psrr_1mhz = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

Error: measure  psrr_1mhz  find(AT) : out of interval
Error: &psrr_1mhz: no such variable.

```
### SS_hot（失敗）
```
                               -------
vdd                                       1.62
ibias                                 0.673206
tail                                  0.915434
ptat                                   0.56315
ctat                               1.65726e-18
sum                               -2.42704e-18
ref                               -2.42704e-18
out                               -2.42704e-18
ripple                                    1.62
vin#branch                                   0
vdd#branch                        -8.04566e-05


No. of Data Rows : 130
 meas ac psrr_1mhz find vdb(out) at=1meg failed!

RESULT psrr_1mhz = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

Error: measure  psrr_1mhz  find(AT) : out of interval
Error: &psrr_1mhz: no such variable.

```
### FF_cold（失敗）
```
                               -------
vdd                                       1.98
ibias                                 0.746757
tail                                   1.11643
ptat                                  0.684647
ctat                              -4.45306e-57
sum                               -4.45131e-57
ref                               -4.45131e-57
out                               -4.45131e-57
ripple                                    1.98
vin#branch                                   0
vdd#branch                        -9.63569e-05


No. of Data Rows : 130
 meas ac psrr_1mhz find vdb(out) at=1meg failed!

RESULT psrr_1mhz = 
ngspice-42 done
Using SPARSE 1.3 as Direct Linear Solver

Error: measure  psrr_1mhz  find(AT) : out of interval
Error: &psrr_1mhz: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
