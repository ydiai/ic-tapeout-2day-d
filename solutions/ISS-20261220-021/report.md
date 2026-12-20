# 驗收報告 — ISS-20261220-021｜Fast-Transient On-DieCap-Free LDO for Multi-GHz GPU Core Power Rail

- 結論：❌ **未通過驗收**（3 輪；工具 `ngspice`；情境 TT, SS_hot, FF_cold）
- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算

| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |
|---|---|---|---|---|---|
| `v_undershoot_mv` | <= | 35.0 mV | — | [] | ❔ UNKNOWN |
| `iq_ua` | <= | 300.0 uA | — | [] | ❔ UNKNOWN |
| `psrr_10mhz_db` | >= | 18.0 dB | — | [] | ❔ UNKNOWN |
| `phase_margin_deg` | >= | 55.0 degree | — | [] | ❔ UNKNOWN |

- 參考範例庫：analog_ldo_behavioral, analog_cs_amp（僅示範寫法，設計與數值由解答自行完成）

## 嘗試紀錄
- 第 1 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有程式碼區塊
- 第 2 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：`let phase_margin_deg = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到
- 第 3 輪（LLM：gemini/gemini-3.6-flash）：靜態檢查未過：沒有程式碼區塊

## 最後一輪的靜態檢查問題
- 沒有程式碼區塊

## 檔案

## 各情境工具輸出（末段）

> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。
