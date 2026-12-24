# RTLLM 評測報告（第三方題目 + testbench，iverilog）

- 題庫共 50 題；參考解在 iverilog 下無法通過而排除 10 題；本次評測 5 題（每題最多 2 輪，第二輪會看到第一輪的模擬輸出）
- 語法可編譯：4/5｜功能通過（第 1 輪）：4/5｜功能通過（含修正輪）：4/5（80.0%）
- 判定：只看題庫自帶 testbench 是否印出 `Your Design Passed`（程式判定，不看 LLM 宣稱）；題庫的 testbench 本身偏小，**通過不等於設計完全正確**

## 依類別
| 類別 | 題數 | 通過 | 通過率 |
|---|---|---|---|
| Arithmetic | 2 | 1 | 50% |
| Control | 1 | 1 | 100% |
| Memory | 1 | 1 | 100% |
| Miscellaneous | 1 | 1 | 100% |

## 逐題
| 題目 | 類別 | 語法 | 功能 | 輪數 |
|---|---|---|---|---|
| accu | Arithmetic | ✅ | ✅ | 1 |
| JC_counter | Control | ✅ | ✅ | 1 |
| LIFObuffer | Memory | ✅ | ✅ | 1 |
| freq_div | Miscellaneous | ✅ | ✅ | 1 |
| adder_16bit | Arithmetic | ❌ | ❌ | 2 |

## 失敗題目的最後一輪錯誤（第一行）
- adder_16bit：`testbench.v:39: error: port ``Cin'' is not a port of uut.`

## 排除的題目（參考解在 iverilog 下不過）
- adder_pipe_64bit：編譯失敗：testbench.v:69: error: Unknown module type: adder_pipe_64bit
- radix2_div：tb 未輸出 Passed
- multi_pipe_4bit：編譯失敗：testbench.v:11: error: Unknown module type: multi_pipe_4bit
- ring_counter：編譯失敗：testbench.v:20: sorry: Assignment to an entire array or to an array slice is not yet supported.
- asyn_fifo：編譯失敗：testbench.v:102: sorry: break statements not supported.
- freq_divbyeven：編譯失敗：testbench.v:24: syntax error
- calendar：tb 未輸出 Passed
- alu：tb 未輸出 Passed
- clkgenerator：tb 未輸出 Passed
- signal_generator：tb 未輸出 Passed

> 來源：RTLLM（Lu et al., ASP-DAC 2024，MIT 授權）。本報告是 agent 寫 RTL 能力的外部指標，與 challenge/tapeout 流程無關。
