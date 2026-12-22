# 驗收報告 — ISS-20261222-034｜6 GHz CMOS Cascode LNA with Inductive Source Degeneration

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `nf_min_db` | <= | 1.5 dB | — | [None, None, None] | ❔ UNKNOWN |
| `s21_db` | between | [14, 17] dB | — | [None, None, None] | ❔ UNKNOWN |
| `s11_db` | <= | -12 dB | — | [None, None, None] | ❔ UNKNOWN |
| `iip3_dbm` | >= | -1 dBm | — | [None, None, None] | ❔ UNKNOWN |
| `stability_k_ratio` | >= | 1.2 ratio | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：rf_lmatch, rf_lc_oscillator（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：nf_min_db=None(UNKNOWN)；s21_db=None(UNKNOWN)；s11_db=None(UNKNOWN)；iip3_dbm=None(UNKNOWN)；stability_k_ratio=None(UNKNOWN)
- 第 2 輪（LLM：groq/openai/gpt-oss-120b）：nf_min_db=None(UNKNOWN)；s21_db=None(UNKNOWN)；s11_db=None(UNKNOWN)；iip3_dbm=None(UNKNOWN)；stability_k_ratio=None(UNKNOWN)
- 第 3 輪（LLM：openrouter/openrouter/free）：nf_min_db=None(UNKNOWN)；s21_db=None(UNKNOWN)；s11_db=None(UNKNOWN)；iip3_dbm=None(UNKNOWN)；stability_k_ratio=None(UNKNOWN)

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```
 not available or has zero length.
Error: RHS "inoise_spectrum[idx]^2/(4*1.380649e-23*300.15*50)" invalid
Warning from checkvalid: vector nf_lin is not available or has zero length.
Error: RHS "10*log10(nf_lin)" invalid
Error: bad fundamental freq v(out)
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[fund_idx])" invalid
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[im3_idx])" invalid
Warning from checkvalid: vector fund_mag is not available or has zero length.
Error: RHS "-60 + (fund_mag - im3_mag)/2" invalid
Error: &nf_min_db: no such variable.
Error: &s21_db: no such variable.
Error: &s11_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &stability_k_ratio: no such variable.

```
### SS_hot（失敗）
```
 not available or has zero length.
Error: RHS "inoise_spectrum[idx]^2/(4*1.380649e-23*300.15*50)" invalid
Warning from checkvalid: vector nf_lin is not available or has zero length.
Error: RHS "10*log10(nf_lin)" invalid
Error: bad fundamental freq v(out)
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[fund_idx])" invalid
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[im3_idx])" invalid
Warning from checkvalid: vector fund_mag is not available or has zero length.
Error: RHS "-60 + (fund_mag - im3_mag)/2" invalid
Error: &nf_min_db: no such variable.
Error: &s21_db: no such variable.
Error: &s11_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &stability_k_ratio: no such variable.

```
### FF_cold（失敗）
```
 not available or has zero length.
Error: RHS "inoise_spectrum[idx]^2/(4*1.380649e-23*300.15*50)" invalid
Warning from checkvalid: vector nf_lin is not available or has zero length.
Error: RHS "10*log10(nf_lin)" invalid
Error: bad fundamental freq v(out)
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[fund_idx])" invalid
Warning from checkvalid: vector out is not available or has zero length.
Error: RHS "mag(v(out)[im3_idx])" invalid
Warning from checkvalid: vector fund_mag is not available or has zero length.
Error: RHS "-60 + (fund_mag - im3_mag)/2" invalid
Error: &nf_min_db: no such variable.
Error: &s21_db: no such variable.
Error: &s11_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &stability_k_ratio: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
