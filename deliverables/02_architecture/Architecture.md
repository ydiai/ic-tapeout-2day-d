# Architecture — 8-bit SAR ADC 數位控制器（SAR logic）

# 8‑bit SAR ADC 數位控制器（`sar_ctrl`） Architecture Document  
**Process**: SkyWater 130 nm (sky130A)  
**時脈週期**: 20 ns (50 MHz)  
**目標**: 在 ≤ 20 個時鐘週期內完成一次 8‑bit 逐次逼近 (SAR) 轉換，支援非同步低有效 reset，提供 DFT、功耗與面積估算。

---

## 1. 系統框圖  

```
          +-------------------+
          |   SAR Controller  |  (sar_ctrl)
          |   (FSM + Logic)   |
          +----+------+-------+
               |      |
   clk  -----> |      | <---- rst_n (async low‑active)
   start ----->|      |
   cmp   <-----|      |
               |      |
   dac[7:0] <---+      +----> result[7:0]
   busy  <-------------------+
   done  <-------------------+
```

**內部子模組**（在同一個 RTL 檔案中實作，無獨立實體）  

| 子模組 | 功能 | 介面 |
|--------|------|------|
| **SAR FSM** | 控制位元搜尋流程、產生 `settle`、`sample`、`update` 控制訊號 | `clk, rst_n, start, cmp → state, next_state` |
| **SAR Logic** | 產生試探碼 `dac`，根據 `cmp` 更新位元 | `state, cmp → dac` |
| **Control Register** | `busy`, `done`, `result` 的暫存與輸出 | `state, dac → busy, done, result` |

---

## 2. SAR FSM  

### 2.1 狀態圖（Mermaid）

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> SET_MSB : start
    SET_MSB --> SETTLE_0 : 1 clk
    SETTLE_0 --> SAMPLE_0 : 1 clk
    SAMPLE_0 --> UPDATE_0 : cmp
    UPDATE_0 --> SETTLE_1 : 1 clk
    SETTLE_1 --> SAMPLE_1 : 1 clk
    SAMPLE_1 --> UPDATE_1 : cmp
    UPDATE_1 --> SETTLE_2 : 1 clk
    SETTLE_2 --> SAMPLE_2 : 1 clk
    SAMPLE_2 --> UPDATE_2 : cmp
    UPDATE_2 --> SETTLE_3 : 1 clk
    SETTLE_3 --> SAMPLE_3 : 1 clk
    SAMPLE_3 --> UPDATE_3 : cmp
    UPDATE_3 --> SETTLE_4 : 1 clk
    SETTLE_4 --> SAMPLE_4 : 1 clk
    SAMPLE_4 --> UPDATE_4 : cmp
    UPDATE_4 --> SETTLE_5 : 1 clk
    SETTLE_5 --> SAMPLE_5 : 1 clk
    SAMPLE_5 --> UPDATE_5 : cmp
    UPDATE_5 --> SETTLE_6 : 1 clk
    SETTLE_6 --> SAMPLE_6 : 1 clk
    SAMPLE_6 --> UPDATE_6 : cmp
    UPDATE_6 --> SETTLE_7 : 1 clk
    SETTLE_7 --> SAMPLE_7 : 1 clk
    SAMPLE_7 --> UPDATE_7 : cmp
    UPDATE_7 --> DONE : 1 clk
    DONE --> IDLE : 1 clk
    IDLE --> IDLE : rst_n==0
    SET_MSB --> IDLE : rst_n==0
    SETTLE_* --> IDLE : rst_n==0
    SAMPLE_* --> IDLE : rst_n==0
    UPDATE_* --> IDLE : rst_n==0
    DONE --> IDLE : rst_n==0
```

> **說明**  
> - `SET_MSB` 為「初始化」狀態，將 `dac` 設為 `8'h80`（最高位 1）。  
> - 每一位元 `i`（0 = MSB, 7 = LSB）由三個子狀態組成：  
>   - `SETTLE_i`：保持當前 `dac` 1 個時鐘週期讓電容式 DAC 穩定。  
>   - `SAMPLE_i`：在下一個時鐘上取樣比較器輸出 `cmp`。  
>   - `UPDATE_i`：根據 `cmp` 決定保留或清除該位元，然後產生下一位元的試探碼。  
> - `DONE` 產生 1‑cycle `done` 脈衝，將最終 `dac` 複製至 `result`，同時 `busy` 下降。

### 2.2 狀態轉移表  

| 現在狀態 | `rst_n` | `start` | `cmp` | 下一狀態 | 輸出/動作 |
|----------|--------|---------|------|----------|-----------|
| IDLE     | 0      | X       | X    | IDLE     | `busy=0, done=0, dac=0` |
| IDLE     | 1      | 1       | X    | SET_MSB  | `busy=1, dac=8'h80` |
| SET_MSB  | 0      | X       | X    | IDLE     | 同上 |
| SET_MSB  | 1      | 0       | X    | SETTLE_0 | `busy=1` |
| SETTLE_i | 0      | X       | X    | IDLE     | 同上 |
| SETTLE_i | 1      | 0       | X    | SAMPLE_i | (保持 `dac`) |
| SAMPLE_i | 0      | X       | X    | IDLE     | 同上 |
| SAMPLE_i | 1      | 0       | X    | UPDATE_i | (取樣 `cmp`) |
| UPDATE_i | 0      | X       | X    | IDLE     | 同上 |
| UPDATE_i | 1      | 0       | X    | (i<7) ? SETTLE_{i+1} : DONE | 更新 `dac` 位元 |
| DONE     | 0      | X       | X    | IDLE     | `result=dac`, `done=1`, `busy=0` |
| DONE     | 1      | 0       | X    | IDLE     | `done` 只持續 1 clk |

> **註**：`X` 表示「不關心」的輸入值。所有狀態在 `rst_n==0` 時立即回到 `IDLE`，確保 reset 能中斷任意進行中的轉換。

---

## 3. 資料路徑與 Critical Path  

### 3.1 資料路徑概述  

```
state (5‑bit) ──► combinational logic ──► dac[7:0] (reg)
                     │
                     └─► cmp (input) ──► update logic ──► next_state
```

- **主要組合邏輯**：根據當前位元索引 (`state[2:0]`) 產生「試探位元掩碼」`mask = 1 << (7 - idx)`，再與 `dac` 進行 OR/AND 操作。  
- **暫存元件**：`dac`、`result`、`busy`、`done` 均為正緣觸發的 D‑FF。  

### 3.2 Critical Path 預估（基於 sky130A 標準單元）  

| 路徑段 | 元件 (典型) | 延遲 (ps) |
|-------|------------|----------|
| state → next_state (combinational) | 2‑input NAND + 2‑input AND | ≈ 120 |
| next_state → state (FF) | D‑FF (setup+clk‑to‑Q) | ≈ 80 |
| state → mask generation (combinational) | 2‑input OR + shift network | ≈ 150 |
| mask + dac → dac_next (combinational) | 2‑input MUX + OR | ≈ 130 |
| dac_next → dac (FF) | D‑FF | ≈ 80 |
| **總 worst‑case** | **≈ 560 ps** (≈ 0.56 ns) |

**結論**：在 20 ns 時鐘下，時序裕度 > 30×，足以滿足 20‑clk 轉換時間限制。實際佈局後的寄生延遲仍會遠低於 5 ns，故不會成為瓶頸。

---

## 4. 時脈 / Reset 策略  

| 信號 | 型別 | 說明 |
|------|------|------|
| `clk` | 正邊緣觸發 | 20 ns 周期 (50 MHz) |
| `rst_n` | 非同步低有效 | 直接驅動所有 FF 的 reset 端，**同步釋放**：在 `clk` 正緣時檢查 `rst_n` 為 1，才允許 FSM 進入非 IDLE 狀態。此策略避免 metastability。 |
| `start` | 1‑cycle 脈衝 | 必須在 `busy=0` 時才有效；若在 `busy=1` 時出現，會被 FSM 忽略（保持 IDLE）。 |

**Reset 行為**  
- 當 `rst_n`
