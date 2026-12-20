# Release Note

- 設計：8-bit SAR ADC 數位控制器（SAR logic）（`sar_ctrl`）
- 目標：sky130A，clock 20 ns，VDD 1.8 V
- 版本：v0.1（展示流程產出；非晶圓廠正式 tape-out）

## Sign-off 摘要（工具判定）
| 項目 | 數值 | 判定 |
|---|---|---|
| setup WNS ≥ 0 (ns) | 13.851993721910663 | PASS |
| hold WNS ≥ 0 (ns) | 0.11332646253291395 | PASS |
| DRC (Magic) = 0 | 0 | PASS |
| DRC (KLayout) = 0 | 0 | PASS |
| Route DRC = 0 | 0 | PASS |
| LVS errors = 0 | 0 | PASS |
| GDS vs DEF XOR = 0 | 0 | PASS |
| IR drop < 5% VDD | 0.0 | PASS |
| EM 分析 | — | N/A |

## 各階段狀態
- 階段 1：PASS
- 階段 2：PASS
- 階段 3：PASS
- 階段 4：PARTIAL
- 階段 5：PASS
- 階段 6：PARTIAL
- 階段 7：PASS
- 階段 8：PARTIAL
- 階段 9：PASS
- 階段 10：PASS

## 已知限制（交付前必讀）
- RTL：使用參考 RTL（LLM 版本未通過黃金 TB）
- DFT：僅隨機圖樣故障模擬，沒有真正的 scan 插入與 ATPG pattern，無 ATE 測試檔
- 時序約束：使用 OpenLane 通用 SDC，非客製約束；IR drop 未提供電源腳位置，僅供參考；未做等價性檢查
- 未包含：Datasheet、封裝與 bonding 資料、foundry tape-out 表單、seal ring/IO pad、MPW 整合
- Silicon 階段只有驗證計畫與假設 D0 的良率模型，沒有任何實測資料
