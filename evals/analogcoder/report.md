# AnalogCoder 評測報告（第三方題庫 + check 腳本，PySpice/ngspice）

- 範圍：題庫 24 題中不需子電路庫的 Amplifier/Opamp/Inverter/CurrentMirror 共 15 題（Id 1~15）；參考解在本機無法通過而排除 4 題；本次評測 5 題（每題最多 2 輪）
- 通過（第 1 輪）：4/5｜通過（含修正輪）：4/5（80.0%）
- 判定：題庫自帶 check 腳本 exit code 為 0（程式判定）。**與論文數字不可直接比較**：本版無 MOSFET 偏壓區域回饋、無 pass@k 多次取樣；題庫的 check 只驗最基本功能（有電流/增益/反相/定電流），**通過不等於設計達到規格**

## 逐題
| Id | 難度 | 類型 | 題目 | 結果 | 輪數 |
|---|---|---|---|---|---|
| 1 | Easy | Amplifier | a single-stage common-source amplifier with resistive load R | ✅ | 1 |
| 2 | Easy | Amplifier | A three-stage amplifier with single input and output (each s | ❌ | 2 |
| 3 | Easy | Amplifier | A common-drain amplifier (a.k.a. a source follower) with res | ✅ | 1 |
| 4 | Easy | Amplifier | A single-stage common-gate amplifier with resistive load R ( | ✅ | 1 |
| 5 | Easy | Amplifier | A single-stage cascode amplifier with two NMOS transistors p | ✅ | 1 |

## 依難度
| 難度 | 題數 | 通過 |
|---|---|---|
| Easy | 5 | 4 |

## 排除的題目（參考解不過）
- p11：execute：IndexError: index 0 is out of bounds for axis 0 with size 0
- p13：execute：IndexError: index 0 is out of bounds for axis 0 with size 0
- p14：execute：IndexError: index 0 is out of bounds for axis 0 with size 0
- p15：execute：IndexError: index 0 is out of bounds for axis 0 with size 0

> 來源：AnalogCoder（Lai et al., AAAI 2025，MIT 授權）。本報告是 agent 寫類比電路拓樸的外部指標，與 challenge/tapeout 流程無關。
