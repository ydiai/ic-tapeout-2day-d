# Test Plan

# Test Plan – 8‑bit SAR ADC 數位控制器 `sar_ctrl`  
**PDK**: sky130A **時脈**: 20 ns (50 MHz) **語言**: Verilog‑2001 (可合成)  

> 本文件僅列出驗證目標、測試項目、覆蓋率目標、回歸策略與已知缺口。所有量測結果皆以 **待確認** 方式標示，除非已在先前的黃金 testbench 中取得實測數值。

---

## 1. 驗證目標 (Verification Objectives)

| # | 目標說明 | 依據 |
|---|----------|------|
| V1 | **功能正確性**：對任意 8‑bit 輸入碼 `Vin_code (0‥255)`，在 `start` 之後 `result` 必須等於 `Vin_code`，且 `done` 為 1‑cycle 脈衝。 | REQ‑F01 |
| V2 | **時序限制**：從 `start` 觸發到 `done` 拉高的週期數 ≤ 20 clk。 | REQ‑T01 |
| V3 | **重置行為**：非同步低有效 `rst_n` 在任意時刻 (包括 conversion 中) 觸發時，`busy` 必須立即回到 0，`done` 失效，`dac`、`result` 皆回到 0。 | REQ‑R01 |
| V4 | **忙碌指示**：`busy` 在 conversion 期間保持 1，僅在 `done` 後回到 0。 | REQ‑B01 |
| V5 | **輸出 DAC 變化**：每個 bit 探測期間 `dac` 必須先保持上一階段值，然後在 **settle cycle** 後根據 `cmp` 更新 (保留或清除) 該位元。 | REQ‑D01 |
| V6 | **資源可合成**：所有程式碼必須符合 Verilog‑2001 可合成子集，無 `initial`、`#delay`、`$display` 等系統任務。 | REQ‑C01 |

---

## 2. 測試項目表 (Test Matrix)

| Test ID | 對應 REQ | 測試方法 (TB) | 通過準則 |
|---------|----------|----------------|-----------|
| **T001** | V1、V5 | **全 256 碼掃描**：使用黃金 testbench，對 `Vin_code = 0‥255` 逐一產生對應的 `cmp` 序列 (理想 comparator)。檢查 `result` 是否等於 `Vin_code`，且 `dac` 在每個 bit 探測後符合二元搜尋規則。 | `result == Vin_code` 且 `dac` 變化符合表 2‑1（每位元只改一次）。 |
| **T002** | V2 | **延遲測量**：在同一測試 TB 中，對每個 `Vin_code` 計算 `done` 上升沿與 `start` 的時鐘差。 | 差值 ≤ 20 clk，所有 256 個碼皆符合。 |
| **T003** | V3 | **中途 Reset**：在 conversion 第 4、6、8 個 bit 時刻，同步斷開 `rst_n` (拉低 1 clk)。觀測 `busy`、`done`、`dac`、`result`。 | `busy` 立即 0、`done` 為 0、`dac`、`result` 皆回 0，且後續再次 `start` 可正常重新開始。 |
| **T004** | V4 | **busy/done 交叉檢查**：在全 256 碼掃描期間，同時監看 `busy` 與 `done` 波形。 | `busy` 在 `done` 前始終為 1，`done` 脈衝結束後 `busy` 立即 0。 |
| **T005** | V6 | **合成檢查**：使用 sky130A 標準合成工具 (e.g., Cadence Genus) 針對 `sar_ctrl` 進行 RTL → GDS 合成，確認無 `initial`、`#`、`$` 系統任務。 | 合成成功且報告中無不可合成語法。 |
| **T006** | V1、V2、V3 | **連續轉換 + Reset 結合**：使用黃金 testbench，執行 1000 次隨機 `Vin_code`，每 10 次隨機插入一次 `rst_n` 低脈衝 (長度 1‑3 clk)。 | 所有非 reset 期間的轉換皆符合 V1、V2；reset 期間行為符合 V3。 |
| **T007** | V1、V5 | **邊界條件**：測試 `Vin_code = 0x00`、`0xFF`、`0x80`、`0x01`、`0xFE`，特別檢查最高位元與最低位元的探測順序與 `dac` 變化。 | `result` 正確、`dac` 變化符合二元搜尋（最高位元先探測）。 |
| **T008** | V1、V2 | **異常 `cmp` 抖動**：在每個 bit 探測期間，對 `cmp` 加入 1‑clk 隨機翻轉 (模擬 comparator 雜訊)。檢查最終 `result` 是否仍正確。 | `result` 必須仍等於 `Vin_code`（因為測試 TB 仍以理想 `cmp` 序列產生，抖動僅作為 robustness 檢查，若失敗則記錄為缺口）。 |

> **註**：所有測試均使用已驗證的「黃金 testbench」作為基礎，該 TB 包含：  
> 1. **全 256 碼掃描** – 產生 `cmp` 序列；  
> 2. **連續轉換** – 連續送出 `start` 脈衝；  
> 3. **中途 reset** – 在 conversion 任意階段斷開 `rst_n`。

---

## 3. 覆蓋率目標 (Coverage Goals)

| 覆蓋類型 | 目標 | 量測工具 | 目標值 |
|----------|------|----------|--------|
| **Line Coverage** | 確保所有 RTL 行皆被執行 | Cadence Incisive/Verilator | ≥ 98 % |
| **Toggle Coverage** | 每個 reg、wire 必須在模擬期間至少切換一次 (0↔1) | 同上 | ≥ 95 % |
| **FSM (State) Coverage** | `sar_ctrl` 內部狀態機 (IDLE, SETTLE, SAMPLE, DONE) 必須全部遍歷 | 同上 | 100 % |
| **Branch Coverage** | 所有 `if/else`、`case` 分支皆被觸發 | 同上 | ≥ 95 % |
| **Assertion Coverage** | 針對 `busy`、`done`、`rst_n` 的即時斷言必須全部通過 | 同上 | 100 % |

> **備註**：若某些分支僅在極端條件下才會出現（例如 `rst_n` 同時在 `settle` 週期被拉低），則以「待確認」標示，並於回歸測試中持續追蹤。

---

## 4. 回歸策略 (Regression Strategy)

| 階段 | 觸發條件 | 執行項目 | 目的 |
|------|----------|----------|------|
| **每日回歸** | 每次 commit 至 Git (CI) | - 全部 **T001‑T004**、**T006** (隨機 256 碼) <br> - 合成檢查 **T005** | 快速捕捉功能與時序回歸 |
| **每週回歸** | 每週末或主要功能變更後 | - 完整 **T001‑T008** <br> - 產生覆蓋率報告，驗證所有目標達成 | 深入驗證與覆蓋率驗證 |
| **發佈前回歸** | Release Candidate (RC)

## 黃金 Testbench（人工撰寫，非 LLM）
- 全 256 個 vin 碼逐一轉換並比對 result
- 連續轉換（back-to-back）
- 轉換中途 reset 後 busy 必須清除，並可再轉換
- 最大延遲量測（≤20 cycles）
