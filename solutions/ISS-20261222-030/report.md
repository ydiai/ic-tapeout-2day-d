# 驗收報告 — ISS-20261222-030｜5GHz Inductive-Degeneration LNA Design Challenge

- 結論：❌ **未通過驗收**（2 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `nf_db` | <= | 1.2 dB | — | [None, None, None] | ❔ UNKNOWN |
| `gain_db` | >= | 15 dB | — | [None, None, None] | ❔ UNKNOWN |
| `s11_db` | <= | -10 dB | — | [None, None, None] | ❔ UNKNOWN |
| `iip3_dbm` | >= | -5 dBm | — | [None, None, None] | ❔ UNKNOWN |
| `inductor_q` | between | [8, 12]  | — | [None, None, None] | ❔ UNKNOWN |
| `k_factor` | >= | 1.2  | — | [None, None, None] | ❔ UNKNOWN |

- 參考範例庫：rf_lmatch, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 電路與響應圖
- `circuit.svg`（瀏覽器直接開啟）
- circuit.svg 為依網表連線自動排版的連接圖；response.svg 為 TT 情境 ngspice 重跑曲線

## 嘗試紀錄
- 第 1 輪（LLM：groq/openai/gpt-oss-120b）：nf_db=None(UNKNOWN)；gain_db=None(UNKNOWN)；s11_db=None(UNKNOWN)；iip3_dbm=None(UNKNOWN)；inductor_q=None(UNKNOWN)；k_factor=None(UNKNOWN)
- 第 2 輪：額度不足：所有 LLM 供應商皆不可用／額度用完：gemini:gemini-3.8-flash: 今日已耗盡（gemini 額度用完：[{
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing det）；gemini:gemini-3.6-flash: 今日已耗盡（gemini 額度用完：[{
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing det）；mistral: 今日已耗盡（mistral 額度/帳務不足（402））；groq: 預估 7529 tokens 超過單次上限 7500，略過；openrouter: 空回應（finish=length，可能思考吃光 max_tokens）

## 檔案
- `solution.sp`

## 各情境工具輸出（末段）
### TT（失敗）
```
s not available or has zero length.
Error: RHS "v(in)/vout" invalid
Warning from checkvalid: vector s11 is not available or has zero length.
Error: RHS "s11*s22 - s12*s21" invalid
PPerror: syntax error in line segment
   (1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
near
                  2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
Error: RHS "(1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))" invalid
Warning from checkvalid: vector vdd_scale is not available or has zero length.
Error: RHS "iavg*1.2*vdd_scale*1000" invalid
Error: &gain_db: no such variable.
Error: &s11_db: no such variable.
Error: &nf_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &k_factor: no such variable.
Error: &power_mw: no such variable.

```
### SS_hot（失敗）
```
s not available or has zero length.
Error: RHS "v(in)/vout" invalid
Warning from checkvalid: vector s11 is not available or has zero length.
Error: RHS "s11*s22 - s12*s21" invalid
PPerror: syntax error in line segment
   (1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
near
                  2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
Error: RHS "(1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))" invalid
Warning from checkvalid: vector vdd_scale is not available or has zero length.
Error: RHS "iavg*1.2*vdd_scale*1000" invalid
Error: &gain_db: no such variable.
Error: &s11_db: no such variable.
Error: &nf_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &k_factor: no such variable.
Error: &power_mw: no such variable.

```
### FF_cold（失敗）
```
s not available or has zero length.
Error: RHS "v(in)/vout" invalid
Warning from checkvalid: vector s11 is not available or has zero length.
Error: RHS "s11*s22 - s12*s21" invalid
PPerror: syntax error in line segment
   (1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
near
                  2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
Error: RHS "(1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))" invalid
Warning from checkvalid: vector vdd_scale is not available or has zero length.
Error: RHS "iavg*1.2*vdd_scale*1000" invalid
Error: &gain_db: no such variable.
Error: &s11_db: no such variable.
Error: &nf_db: no such variable.
Error: &iip3_dbm: no such variable.
Error: &k_factor: no such variable.
Error: &power_mw: no such variable.

```

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
