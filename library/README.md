# 範例庫（library）

已用 ngspice / iverilog / python3 實際執行驗證過的參考設計，供 solver_agent 解題時當作「寫法與結構」的 few-shot 範例。

| id | 領域 | 格式 | 內容 |
|---|---|---|---|
| analog_sallen_key_lpf | analog | sp | 二階 Sallen-Key 巴特沃斯低通（.ac 量 3 dB 頻率/增益/峰值/衰減） |
| analog_cs_amp | analog | sp | NMOS 共源極放大器 + 電流鏡偏置（增益/頻寬/功耗） |
| analog_ldo_behavioral | analog | sp | 行為式 LDO（負載步階 droop、負載調整率） |
| analog_bandgap_banba | analog | sp | Banba 電流模式帶隙（TC、1MHz PSRR、啟動時間、靜態電流；含啟動電阻） |
| mixed_sample_hold | mixed | sp | 取樣保持（開關 + 保持電容：取樣誤差/掉電率/建立時間） |
| mixed_cdac_msb | mixed | sp | 8-bit 電容 DAC MSB 大躍遷（LSB 與建立時間；SAR ADC 階段 6 用） |
| mixed_sar_adc_sndr | mixed | py | 10 位元 SAR ADC 行為模型，純 Python FFT 算 SNDR/ENOB/SFDR |
| digital_sync_fifo | digital | sv | 同步 FIFO + cycle-accurate 參考模型 testbench |
| digital_uart_tx | digital | sv | UART 傳送器 + 接收監視器 testbench |
| rf_lc_bandpass | rf | sp | 並聯 LC 帶通（中心頻率/頻寬/插入損耗） |
| rf_lmatch | rf | sp | L 型阻抗匹配（回波損耗/匹配頻寬） |
| rf_lc_oscillator | rf | sp | 交叉耦合 NMOS LC 振盪器（起振、頻率、振幅、功耗） |
| rf_colpitts_bjt | rf | sp | 共基極 BJT Colpitts（約 100 MHz；示範正確 .model NPN 與起振量測） |

## 怎麼被使用
`solver_agent.solve()` 依 issue 的 `solver_format`（必須相同）、領域（+3 分）與關鍵字（每個 +1 分）挑最多 2 個範例，附在 prompt 後面，總長上限約 7000 字元。
範例只示範做法；解答仍必須依本題規格重新設計，RESULT 名稱用本題 spec 名稱，數字由實際量測得到。驗收一律由工具判定。
設環境變數 `IC_LIBRARY=0` 可關閉（省 token：每次解題的 prompt 約多 2~3k tokens）。

## 品質保證（tests/test_flow.py）
- 每個範例都會跑過驗收程式（3 個 corner / seed），且量測值必須落在 `meta.yaml` 的 `expect` 範圍內。
- 數位 testbench 有「變異測試」：故意在 UART/FIFO 注入 bug，testbench 必須抓得到。
- 範例的限制：類比/RF 使用理想元件與 level-1 模型，只代表此模型，不代表任何真實製程。

## 新增範例
1. 建立 `library/<id>/design.<sp|sv|py>`，遵守驗收程式的規則（sp：各一行 `.param VDD_SCALE=1.0` 與 `.temp 27`；sv：`parameter SEED`；py：第一行 `SEED = 1`）。
2. 建立 `meta.yaml`：`id, domain, format, title, keywords, summary, expect（量測名稱→[下限, 上限]）, lessons`。
3. 執行 `pytest`，確認它通過驗收並落在 expect 範圍內。


## 獨立 golden 驗收（harness 自己的 testbench）
涵蓋：同步 FIFO、UART TX、計數器、arbiter（`icflow/golden.py`）。agent 自評 PASS 後再由 harness 驗一次；不適用則報告寫「未套用」。


## RTLLM 外部基準（第三方題目）
`python -m icflow rtllm --rtllm-dir <RTLLM clone> [--only counter_12,Memory] [--limit 5] [--attempts 2]`，或 GitHub Actions「RTLLM 外部基準評測」。
題庫（MIT）只在執行時 clone，不放進本 repo；50 題中約 40 題的參考解在 iverilog 下可通過，其餘排除並列出原因。報告：`evals/rtllm/report.md`。
