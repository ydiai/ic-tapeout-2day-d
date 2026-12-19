# Tape-out Checklist（由程式依報告填寫）

| 項目 | 狀態 |
|---|---|
| GDSII 檔案存在且非空 | ✅ PASS |
| RTL 黃金 TB 0 mismatch | ✅ PASS |
| RTL 為 LLM 撰寫版本（非 fallback） |  N/A（使用參考 RTL） |
| setup WNS ≥ 0 (ns) | ✅ PASS |
| hold WNS ≥ 0 (ns) | ✅ PASS |
| DRC (Magic) = 0 | ✅ PASS |
| DRC (KLayout) = 0 | ✅ PASS |
| Route DRC = 0 | ✅ PASS |
| LVS errors = 0 | ✅ PASS |
| GDS vs DEF XOR = 0 | ✅ PASS |
| IR drop < 5% VDD | ✅ PASS |
| EM 分析 |  N/A |

> **這是開源 sky130 的展示流程，不是任何晶圓廠的正式 tape-out**：未做 foundry DRC deck 完整簽核、沒有 seal ring/IO pad/MPW 整合、沒有保證金/NDA。
