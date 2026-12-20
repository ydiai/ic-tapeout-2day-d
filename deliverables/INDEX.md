# 交付文件索引

| # | 階段 | 狀態 | 工具/來源 | 結果 | 文件 |
|---|---|---|---|---|---|
| 1 | Planning（PRD、Project Schedule） | ✅ PASS | LLM | PRD（LLM）+ 兩天時程（程式） | PRD.md、Project_Schedule.md |
| 2 | Architecture（Architecture Document） | ✅ PASS | LLM | 架構文件（LLM 撰寫） | Architecture.md |
| 3 | Specification（Design Specification） | ✅ PASS | LLM | 設計規格（LLM 撰寫；介面表由程式帶入） | Design_Specification.md |
| 4 | RTL（RTL Source、Lint Report） | 🟡 PARTIAL | Verilator+iverilog | ⚠️ LLM RTL 未通過，已改用參考 RTL；lint warnings=0，黃金 TB 0 mismatch，延遲 17 cycles | sar_ctrl.v、Lint_Report.md |
| 5 | Verification（Test Plan、Coverage Report） | ✅ PASS | Verilator | 黃金 TB 全過；覆蓋率 94.0% | Test_Plan.md、Coverage_Report.md、sar_ctrl.annotated.v |
| 6 | Analog（Schematic、SPICE Report） | 🟡 PARTIAL | ngspice | 部分量測未達標/未取得；見報告 | cdac_schematic_netlist.sp、Schematic.md、SPICE_Report.md |
| 7 | Synthesis（Synthesis Report） | ✅ PASS | Yosys | cells=85，flops=23（通用閘庫） | Synthesis_Report.md、netlist_generic.v |
| 8 | DFT（Scan / ATPG Report） | 🟡 PARTIAL | faultsim（自製） | 隨機圖樣 stuck-at 覆蓋 100.0%（174 故障）；無真 ATPG/scan 插入 | Scan_ATPG_Report.md |
| 9 | Physical Design（Floorplan、P&R Report） | ✅ PASS | OpenLane 2 | OpenLane 完成；instance=169 | openlane_log_tail.txt、metrics.json、floorplan_0_openroad-floorplan.log、pnr_0_cts.rpt、pnr_1_antenna.rpt、pnr_2_openroad-globalplacementskipio.log |
| 10 | Sign-off（STA、DRC、LVS、IR/EM Report） | ✅ PASS | OpenLane(OpenSTA/Magic/Netgen/OpenROAD) | 8 PASS / 0 FAIL / 0 UNKNOWN | STA_0_checks.rpt、STA_1_clock.rpt、STA_2_max.rpt、DRC_0_drc_violations.magic.rpt、DRC_1_magic-drc.log、DRC_2_klayout-drc.log |
| 11 | Tape-out（GDSII、Tape-out Checklist） | ✅ PASS | OpenLane + 程式 checklist | GDSII 599 KB；checklist FAIL=0 UNKNOWN=0；交付包 30 個檔案 | sar_ctrl.gds、Tape-out_Checklist.md、package/MANIFEST.md、package/Release_Note.md、package/rtl/rtl.f |
| 12 | Silicon（Validation Report、Yield Report） | 🧮 MODEL | 模型 | 驗證計畫（無實測）+ Murphy 良率模型（假設 D0） | Validation_Report.md、Yield_Report.md |

> ✅ 工具實際執行且由程式判定　🟡 部分/近似　🧮 模型（非實測）　📝 計畫　⏭️ 略過（缺工具）
