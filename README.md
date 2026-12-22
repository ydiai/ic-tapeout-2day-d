# ic-tapeout-2day — 兩天內 RTL → GDSII，每階段留工程文件並寄 email

題目：8-bit SAR ADC 的**數位控制器**（`sar_ctrl`），開源 sky130A。固定介面與行為在 `config/design.yaml` 的 `contract`。

| Day | 階段（文件） | 主要工具 |
|---|---|---|
| 1 | Planning（PRD、Schedule）／Architecture／Specification／RTL（+Lint）／Verification（Test Plan、Coverage）／Analog（Schematic、SPICE）／Synthesis | LLM（Groq）、Verilator、iverilog、ngspice、Yosys |
| 2 | DFT／Physical Design（Floorplan、P&R）／Sign-off（STA、DRC、LVS、IR/EM）／Tape-out（GDSII、Checklist）／Silicon（Validation、Yield） | 自製 faultsim、OpenLane 2（OpenROAD/Magic/Netgen）、模型 |

每天寄一封信：本文是各階段狀態表，附件是當天文件 zip（Day 2 含 GDSII）。文件也 commit 在 `deliverables/`，索引 `deliverables/INDEX.md`。

## 誠實邊界
- **LLM 寫的**：PRD、Architecture、Spec、Test Plan、RTL、SPICE 網表。**工具跑的、程式判定的**：lint、模擬、覆蓋率、合成、P&R、Sign-off。LLM 的文字宣稱不算 PASS。
- **RTL 驗證用人工寫的黃金 testbench**（256 碼＋連續轉換＋中途 reset），不是 LLM 寫的。LLM RTL 最多修 3 輪；仍不過就改用參考 RTL（`fallback_to_reference_rtl`），所有文件與信件會標 ⚠️ 並降為 PARTIAL。
- **DFT 是近似**：隨機圖樣 stuck-at 故障模擬（全掃描假設），沒有真正 scan 插入與 deterministic ATPG。
- **Silicon 沒有實測**：Validation 是計畫（量測欄 N/A）；Yield 是 Murphy 模型，D0 為假設值。
- **Sign-off 判定只看 OpenLane `final/metrics.json`**；缺 key → UNKNOWN（不算 PASS）。OpenLane 無 EM sign-off，標 N/A。
- 這是展示流程，**不是任何晶圓廠的正式 tape-out**（無 seal ring、IO pad、foundry 完整 DRC deck）。
- 缺 OpenLane 時 Day 2 會把 9–11 標為 SKIPPED，**絕不產生假的 layout**。

## Token / API 預算（Groq 免費層：8K TPM、200K TPD，組織共用）
`config/design.yaml` → `budget`：Day 1 ≤ 110k、Day 2 ≤ 50k；超過就略過該 LLM 文件（標明原因），不會繼續燒。每次呼叫間隔 `IC_MIN_INTERVAL`（預設 20s）。
**這兩天請暫停其他用同一個 Groq 組織的排程**（如 mtk-team-agents、每日電路 agent），否則會中途 429。

## 使用
```bash
pip install -r requirements.txt && sudo apt-get install -y yosys verilator iverilog ngspice g++ make
python -m pytest -q                       # 不需 API key
python -m icflow day1 --mock              # 全流程自我測試（LLM 內容為 mock，工具是真的）
GROQ_API_KEY=... python -m icflow day1
pip install openlane && python -m icflow day2   # Day 2 需要 docker 或本機 OpenROAD 等工具
python -m icflow mail --day 1 --dry-run
```
GitHub Actions（`tapeout-2day.yml`）：`auto` 模式第一次跑 Day 1、**隔天**跑 Day 2、之後不動作（`state/progress.json`；要重來就刪它）。手動觸發可選 `day1/day2`、`mock`、`same_day`。
Secrets：`GROQ_API_KEY`、`SMTP_HOST`、`SMTP_PORT`、`SMTP_USER`、`SMTP_PASS`、`MAIL_TO`（可選 `MAIL_FROM`）。Gmail 用應用程式密碼。Workflow permissions 要 Read and write。

## 第一次真跑時請檢查（我在沙盒無法測 OpenLane）
1. Day 2 的 `09_physical_design/openlane_log_tail.txt`：`openlane --dockerized` 是否成功拉 image、PDK 是否經 ciel 取得。
2. `09_physical_design/metrics.json` 的實際 key 名稱是否被 `day2.checks()` 的 regex 命中；沒命中的項目會顯示 UNKNOWN，把 key 名貼給我即可調整。
3. 若 runner 磁碟不足（約 14GB 可用），workflow 已先清除預裝套件。
4. 設計很小，P&R 失敗的話優先調 `openlane_run.prepare()` 的 `FP_CORE_UTIL` 或 `clock_period_ns`。

## issue_generator_agent（出 IC 設計難題）

兩種模式，輸出同一種結構化 issue（`issues/ISS-*.md` 給人看、`.json` 給程式、`.topic.json` 可直接放進每日電路 agent 的題庫）：

- **auto**：agent 自主出題。`config/issue_themes.yaml` 有 analog / digital / mixed / rf 各 6 個 GPU/AI 加速器情境的主題種子（LDO/IVR、StrongARM 比較器、CTLE、async FIFO、NoC credit flow control、SAR ADC、PLL jitter、LNA、VCO、Class-E PA…）。domain 沒指定就輪替；同 domain 內選最久沒出的主題；與近 20 題相似度 >0.6 會被退回重出。
- **user**：你給規格（自由文字或 YAML）。agent 只補 corners、驗收方法、取捨、常見陷阱。**你的數值必須原樣出現在 specs**（帶單位的數字逐一比對；YAML 的 `specs` 直接鎖定，LLM 改不了）。規格互相矛盾時照寫並在 tradeoffs/警示指出，不會偷偷改你的數字。

```bash
python -m icflow issue --mode auto --domain rf
python -m icflow issue --mode user --spec-file my_spec.yaml
python -m icflow issue --mock                      # 不需 API key
python -m icflow mail --issue-file issues/ISS-....md
```
GitHub Actions：`issue-generator.yml`（手動觸發選 mode/domain/spec；排程每週一出一題；會 commit、建立帶 `design-challenge` 標籤的 GitHub Issue、寄 email）。

**程式把關（不信任 LLM 自我宣稱）**：schema 完整性、規格至少 4 條且量化、snake_case 與單位、數值合理範圍（如 PM 20–90°、NF 0–15 dB）、ENOB↔SNDR 一致性警示、驗收指標必須對應 spec 名稱、難度下限（預設 4）、corners ≥3、pitfalls ≥2。用盡重試仍未通過的題目仍會輸出，但標 ⚠️ 並列出原因。
**誠實聲明**：「NVIDIA 等級」指的是高速/高整合 AI 加速器的**情境與難度**；規格值是物理合理的**虛構**數字，不是任何公司的真實產品規格。每題約 3–8k tokens，上限 `budget.issue_tokens`（預設 30k/天）。

## 出題 → 解題 → 驗收（`icflow challenge`）

```
issue_generator_agent（auto / user 規格）──► solver（LLM 寫 .sp/.sv/.py）──► verifier（程式在 3 個情境真跑，取最差值判定）──► 報告 + GitHub Issue 留言 + email
                                                 ▲ 未達標：把最差情境的數字與工具錯誤回饋，最多 3 輪 ┘
```
```bash
python -m icflow challenge --mode auto --domain mixed            # 自主出題 + 解 + 驗收
python -m icflow challenge --mode user --spec-file my_spec.yaml  # 你的規格 + 解 + 驗收
python -m icflow solve --issue-json issues/ISS-....json          # 只解既有題目
python -m icflow challenge --mock --selftest sp                  # 管線自我測試（sp/sv/py）
```
輸出：`solutions/<ISS>/`（解答檔、`report.md`、`result.json`）。GitHub Actions：`challenge.yml`（手動選 mode/domain/spec；每週二自動一題；建立 Issue、留言驗收結果、加 `verified-pass/fail` 標籤、寄信）。

**驗收怎麼防作弊/防誤判**
- 數字只認工具輸出：sp 的 `RESULT` 必須來自 `.meas`/`$&變數`；sv 必須印變數；原始碼含「RESULT name = 數字常數」直接退回。py 無法完全杜絕（程式碼可自行算出任何值），所以 py 類題目的可信度較低，報告不會特別放大。
- 多情境取最差：sp 以 3 組 PVT 驗收（驗收程式改寫 `.param VDD_SCALE` 與 `.temp`：TT 1.0/27C、SS_hot 0.9/125C、FF_cold 1.1/−40C）；sv/py 以 3 個 seed（sv 用 `-Ptb.SEED`）。任一情境不過就是不過；缺輸出是 UNKNOWN，不是 PASS。
- 靜態檢查：禁 shell/write/外部 include、禁 `$system/$fopen`、py 禁 os/sys/subprocess/open/eval；sp 必須各恰好一行 `.param VDD_SCALE` 與 `.temp`。
- 每輪約 4–6k tokens，上限 `budget.solve_tokens`（預設 40k/天）；`--mock` 的解答不對應 mock 題目，所以驗收**必須 FAIL**（測試有確認）——只有 `--selftest` 的題目才會 PASS。

**限制**：驗收使用內嵌理想/level-1 模型與簡化 corner（供電比例＋溫度），不是 foundry corner 或蒙地卡羅；真 LLM 解 NVIDIA 等級難題的成功率我沒有實測，預期很多題會 FAIL，這是正常的（報告會列出最差情境的數字）。


## LLM 供應商 fallback（Gemini → Groq → OpenRouter → Mistral）

Groq 額度（TPD／429）用完後，自動依序換下一家；沒設金鑰的會略過。全部走 OpenAI 相容 API（標準函式庫 urllib，不需額外套件）。

| 供應商 | Secret | 模型（預設，可用 repo Variable 覆寫） | 備註 |
|---|---|---|---|
| Groq | `GROQ_API_KEY` | `openai/gpt-oss-120b`（`IC_MODEL`） | 8K TPM／200K TPD；預估 >7500 tokens 的請求直接跳過 Groq |
| Gemini | `GEMINI_API_KEY` | `gemini-3.8-flash`（`GEMINI_MODEL`） | 預設 `reasoning_effort=low`（`GEMINI_REASONING`），免費層額度請以 AI Studio 為準 |
| OpenRouter | `OPENROUTER_API_KEY` | `openrouter/free`（`OPENROUTER_MODEL`，可指定 `xxx:free`） | `:free` 每分鐘 20、每日 50 次（儲值 $10 後 1000）；程式預設每日上限 45（`OPENROUTER_DAILY_REQUESTS`），失敗請求也計次 |
| NVIDIA NIM | `NVIDIA_API_KEY` | `openai/gpt-oss-120b`（`NVIDIA_MODEL`） | build.nvidia.com 免費端點，需手機驗證，限速未公開；**模型名請以該站模型頁 View Code 的 `model=` 為準**；`NVIDIA_MODEL` 可用逗號列多個（各自記耗盡），例如 `模型A,模型B`；404 的模型當天略過 |
| 智譜 BigModel | `ZHIPU_API_KEY` | `glm-4.7-flash`（`ZHIPU_MODEL`） | open.bigmodel.cn 免費、並發 1、200K 上下文；預設送 `thinking: disabled`（`ZHIPU_THINKING` 設空字串則不送）；餘額/用量上限會被視為耗盡 |
| Mistral | `MISTRAL_API_KEY` | `mistral-small-latest`（`MISTRAL_MODEL`） | 免費 Experiment 方案需同意資料用於訓練；若帳號是未啟用的 Free mode，API 會回 402，會被視為耗盡而略過 |

- 順序可用 Variable `IC_PROVIDERS` 改，例如 `gemini,groq`。
- 判定「耗盡」：429 內含 per-day／quota／TPD、HTTP 402、401/403、OpenRouter 達每日上限 → 當天（UTC）標記耗盡，記在 `state/providers.json`，之後不再重試。每分鐘類 429 則等 Retry-After 後重試同一家。
- 暫時性錯誤（5xx、空回應、400/413）→ 這次改試下一家，不標記耗盡。
- 全部不可用 → 丟 `BudgetExceeded`，該階段 LLM 文件標為略過（與以前行為一致）。
- 各階段 token 預算（`config/design.yaml` budget）仍是跨供應商的總閘門；每家實際用量見 `state/providers.json` 與 log 的 `[llm]` 行。
- 注意：不同模型的輸出品質／格式遵循度不同；RTL、題目與解答仍一律經工具驗證，不會因換模型而放寬判定。
- 免費層額度與模型名稱常變動，上表為 2026-12 查到的資訊，請以各家官方頁面為準。


## 範例庫（library/）
`library/` 內有 10 個已驗證的 analog / digital / mixed / rf 參考設計（見 `library/README.md`）。解題時 solver_agent 會依領域、格式與關鍵字挑 1~2 個附在 prompt 作為寫法參考；`IC_LIBRARY=0` 可關閉。這些範例都被納入測試：必須通過驗收程式並落在預期範圍內，數位 testbench 還要能抓到注入的 bug。
