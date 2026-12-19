# Design Specification

## 固定介面（由程式帶入，LLM 不可改）
```
input  wire       clk
input  wire       rst_n     // 非同步低有效 reset
input  wire       start     // 1-cycle pulse：開始一次轉換
input  wire       cmp       // 比較器輸出：1 表示 Vin >= Vdac
output reg  [7:0] dac       // 送往電容式 DAC 的試探碼
output reg  [7:0] result    // 轉換結果，done=1 時有效
output reg        busy      // 轉換中為 1
output reg        done      // 1-cycle pulse，表示 result 有效
```

# Design Specification – SAR ADC Digital Controller (`sar_ctrl`)  
**Project**: 8‑bit SAR ADC – Digital Control Logic  
**Process**: SkyWater 130 nm PDK (sky130A)  
**Clock**: 20 ns (50 MHz)  

> 本文件以繁體中文撰寫，採用 Markdown 格式，所有需求皆以 **REQ‑xxx** 編號，方便在 Test Plan 中對應驗證。未確定的數值或行為以 **「待確認」** 標示。  

---

## 1. 目標概述  

`sar_ctrl` 為一個純數位控制器，負責 8‑bit SAR (Successive Approximation Register) 轉換的時序與狀態管理。它接受外部 **start** 脈衝、比較器輸出 **cmp**，產生 DAC 探測碼 **dac**、最終結果 **result**、以及狀態訊號 **busy**、**done**。  

- **功能**：在 **start** 觸發後，以二元搜尋方式於最多 20 個時鐘週期內完成 8 位元的逐位逼近，並在 **done** 週期內提供正確的結果。  
- **重設**：非同步低有效 **rst_n** 必須能在任意時刻立即中止正在進行的轉換，將所有輸出回到 idle 狀態。  

---

## 2. 介面定義  

| Port | Direction | Width | 說明 |
|------|-----------|-------|------|
| `clk`   | input  | 1 | 系統時鐘，週期 20 ns |
| `rst_n` | input  | 1 | 非同步低有效 reset |
| `start` | input  | 1 | 1‑cycle 脈衝，觸發一次 SAR 轉換 |
| `cmp`   | input  | 1 | 比較器輸出，`1` 表示 `Vin ≥ Vdac` |
| `dac`   | output | 8 | 送往電容式 DAC 的探測碼 |
| `result`| output | 8 | 轉換完成時的數位結果（`done` 為 1 時有效） |
| `busy`  | output | 1 | 轉換期間為 `1`，空閒時為 `0` |
| `done`  | output | 1 | 1‑cycle 脈衝，表示 `result` 已有效 |

> **註**：所有輸出皆為 **reg** 型別，以符合同步設計需求。

---

## 3. 功能規格  

| REQ‑ID | 需求描述 | 依賴 |
|--------|----------|------|
| **REQ‑F001** | 在 **idle** 狀態（`busy=0`、`done=0`）時，`dac` 必須保持上一次轉換結束時的值（即 `result`），除非在 **reset** 後被強制清零。 | – |
| **REQ‑F002** | 接收到 **start** 的 1‑cycle 脈衝時，若 `busy=0`，控制器必須進入 **conversion** 狀態，`busy` 立即拉高，`dac` 於同一個時鐘週期設定為 `8'h80`（即 0b1000_0000）。 | REQ‑F001 |
| **REQ‑F003** | 若 **start** 脈衝在 `busy=1`（轉換進行中）時出現，必須忽略此指令，保持目前的轉換流程不變，且 **busy**、**done** 不受影響。 | REQ‑F002 |
| **REQ‑F004** | 每個位元的搜尋流程需遵守 **「settle → decision → update」** 三階段：<br>1. **settle**：在設定當前位元後，等待 1 個時鐘週期讓 DAC 穩定。<br>2. **decision**：在下一個時鐘週期讀取 **cmp**，決定保留或清除該位元。<br>3. **update**：根據決策更新 `dac`，並準備搜尋下一較低位元。 | REQ‑F002 |
| **REQ‑F005** | 位元搜尋順序為 MSB → LSB（bit7 → bit0），共 8 個位元。每個位元完成後，`dac` 必須在 **decision** 週期結束時已反映最新的位元值。 | REQ‑F004 |
| **REQ‑F006** | 8 個位元全部處理完畢後，`result` 必須等於最終的 `dac` 值，`done` 拉高 1 個時鐘週期，`busy` 立即回到 `0`。 | REQ‑F005 |
| **REQ‑F007** | 若在任意 **settle** 或 **decision** 週期內收到 **rst_n=0**，控制器必須立即終止當前轉換，將 `busy=0`、`done=0`、`dac=8'h00`（或待確認的 reset 值）且回到 **idle**。 | REQ‑F001、REQ‑F006 |
| **REQ‑F008** | 在 **reset** 後，`start` 必須只能在 `rst_n` 重新變為 `1` 後才被接受。 | REQ‑F007 |

---

## 4. 時序規格  

### 4.1 基本時序圖（單次轉換）

```
clk ──┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐┌─┐
      ││ ││ ││ ││ ││ ││ ││ ││ ││ ││ ││ ││ ││ │
      └─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘└─┘
      ^   ^   ^   ^   ^   ^   ^   ^   ^   ^
      |   |   |   |   |   |   |   |   |   |
   start  S0  C0  S1  C1  S2  C2  S3  C3  ...  S7 C7  DONE
```

- **Sx**：settle 週期（DAC 設定後等待 1 clk）  
- **Cx**：decision 週期（讀取 `cmp`，更新 DAC）  

### 4.2 最大轉換延遲  

| 項目 | 時鐘週期數 | 計算方式 |
|------|------------|----------|
| start → first settle (S0) | 1 | `start` 觸發即設定 `dac=8'h80` |
| 每個位元 (settle + decision) | 2 × 8 = 16 | 8 bits × (settle + decision) |
| done 脈衝產生 | 1 | 完成第 8 位元的 decision 後於下一 clk 產生 `done` |
| **總計** | **18** | ≤ 20 cycles（符合 REQ‑F006） |

> **備註**：若在某些實作中需要額外的 pipeline 或 safety margin，可在 **reset** 期間加入 1‑cycle 的 “flush” 週期，仍不會超過 20 cycles。  

### 4.3 Reset 時序  

| 時間點 | 行為 |
|--------|------|
| 任意時刻 `rst_n` 由 `1 → 0` | 所有寄存器同步清除：`busy←0`、`done←0`、`dac←8'h00`（或待確認的 reset 值） |
| `rst_n` 重新變為 `1` | 控制器回到 **idle**，等待下一個合法的 `start` 脈衝 |

---

## 5. Reset 行為  

| REQ‑ID | 需求描述 |
|--------|----------|
| **REQ‑R001** | **非同步低有效** `rst_n` 必須在任何時鐘相位都能立即觸發 reset，且不需要等待正緣。 |
| **REQ‑R002** | Reset 必須把 **所有** 狀態寄存器（包括位元指標、暫存的 `dac`、`result`、`busy`、`done`）回到預設值，確保後續 `start` 能得到正確的初始化。 |
| **REQ‑R003** | 在 reset 期間若有 `start` 脈衝出現，必須被忽略，且不會產生任何 `busy`、`done` 或 `dac` 變化。 |
| **REQ‑R004** | Reset 完成後，`busy` 必須為 `0`，`done` 必須為 `0`，`dac` 必須為 `8'h00`（或待確認的 reset 值），`result` 保持上一次的值（不必清除）。 |

---

## 6. 邊界條件與錯誤處理  

| REQ‑
