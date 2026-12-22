from __future__ import annotations

import datetime as _dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from .common import STATE, TEMPLATES, rw_json, wjson
from .ledger import BudgetExceeded, Ledger  # noqa: F401


MOCK_ISSUES = {
    "analog": ("On-die LDO for GPU core rail", "ngspice", "sp", [
        ("undershoot_mv", "<=", 60, "mV"), ("psrr_10mhz_db", ">=", 35, "dB"), ("pm_deg", ">=", 50, "deg"), ("iq_ua", "<=", 80, "uA")]),
    "digital": ("Async FIFO across 2 clock domains", "iverilog", "sv", [
        ("data_errors", "<=", 0, "count"), ("min_throughput_pct", ">=", 80, "%"), ("full_flag_late_cycles", "<=", 0, "cycles"), ("sync_stages_ns", "<=", 4, "ns")]),
    "mixed": ("10-bit SAR ADC with CDAC mismatch", "python", "py", [
        ("enob_bits", ">=", 9.0, "bit"), ("sndr_db", ">=", 55.0, "dB"), ("inl_lsb", "<=", 1.0, "LSB"), ("power_uw", "<=", 900, "uW")]),
    "rf": ("5GHz LNA with inductive degeneration", "ngspice", "sp", [
        ("nf_db", "<=", 2.0, "dB"), ("s21_db", ">=", 15, "dB"), ("s11_db", "<=", -10, "dB"), ("iip3_dbm", ">=", -8, "dBm")]),
}


MOCK_SOLUTIONS = {
    "sp": """```spice name=solution.sp
* RC low-pass（selftest 解答）
.param VDD_SCALE=1.0
.temp 27
V1 in 0 DC {VDD_SCALE} AC 1
R1 in out 1k
C1 out 0 159n
.control
ac dec 50 10 100k
meas ac f3db_hz when vdb(out)=-3.0103
meas ac dc_gain_db find vdb(out) at=10
let vout_ratio = 10^(dc_gain_db/20)
let settle_dummy_x = vout_ratio/vout_ratio
echo "RESULT vout_ratio = $&vout_ratio"
echo "RESULT settle_dummy_x = $&settle_dummy_x"
quit
.endc
.end
```""",
    "sv": """```systemverilog name=solution.sv
module tb;
  parameter SEED = 1;
  integer i, seed, tested = 0, mono = 0, neg = 0, code, prev = 0;
  real v, err, maxerr, x;
  initial begin
    seed = SEED; maxerr = 0;
    for (i = 0; i < 4000; i = i + 1) begin
      seed = SEED * 1000 + i;
      v = ($urandom(seed) % 100000) / 100000.0;
      x = v * 255.0; code = $rtoi(x + 0.5);
      err = x - code; if (err < 0) err = -err;
      if (err > maxerr) maxerr = err;
      if (code < 0) neg = neg + 1;
      tested = tested + 1;
    end
    for (i = 0; i < 256; i = i + 1) begin
      code = $rtoi((i / 255.0) * 255.0 + 0.5);
      if (code < prev) mono = mono + 1;
      prev = code;
    end
    $display("RESULT max_err_lsb = %f", maxerr);
    $display("RESULT codes_tested = %0d", tested);
    $display("RESULT monotonic_violations = %0d", mono);
    $display("RESULT neg_codes = %0d", neg);
    $finish;
  end
endmodule
```""",
    "py": """```python name=solution.py
SEED = 1
import random, math
r = random.Random(SEED)
bits, n = 8, 20000
sig = noise = 0.0
clip = 0
for _ in range(n):
    x = r.uniform(-1, 1)
    q = round((x + 1) / 2 * (2 ** bits - 1))
    xq = q / (2 ** bits - 1) * 2 - 1
    sig += x * x
    noise += (x - xq) ** 2
sndr = 10 * math.log10(sig / noise)
print(f"RESULT sndr_db = {sndr}")
print(f"RESULT enob_bits = {(sndr - 1.76) / 6.02}")
print(f"RESULT samples = {n}")
print(f"RESULT clip_count = {clip}")
```""",
}


class MockLLM:
    """管線自我測試：固定輸出。文件內容明確標示 [mock]。"""
    def complete(self, system: str, user: str, max_tokens: int = 2000, tag: str = "", compact: str | None = None) -> str:
        if tag.startswith("issue"):
            import json, re
            m = re.search(r"domain=(\w+)", user)
            d = m.group(1) if m and m.group(1) in MOCK_ISSUES else "analog"
            title, tool, fmt, sp = MOCK_ISSUES[d]
            if "使用者規格" in user:        # user 模式：把帶單位的數值原樣放進 specs
                pairs = re.findall(r"(\d+(?:\.\d+)?)\s*(dB|mV|MHz|GHz|ns|ps|uA|mA|%)", user.split("使用者規格")[1])
                extra = [(f"req{i}_{u.lower()}", ">=", float(n), u) for i, (n, u) in enumerate(pairs)]
                sp = (extra + sp)[:max(4, len(extra))]
            issue = {"title": title + " [mock]", "domain": d, "theme": title, "scenario": "[mock] 情境\n第二行\n第三行", "difficulty": 4,
                     "process_assumption": "[mock] 內嵌模型", "specs": [{"name": n, "op": o, "target": t, "unit": u, "cond": "TT 27C"} for n, o, t, u in sp],
                     "corners": ["TT 27C", "SS -40C", "FF 125C"], "constraints": ["[mock] 面積/功耗限制"], "tradeoffs": ["[mock] A 與 B 互相拉扯"],
                     "pitfalls": ["[mock] 只看 TT", "[mock] 忽略啟動"], "acceptance": {"tool": tool, "testbench_sketch": "[mock]", "metrics": [x[0] for x in sp]},
                     "deliverables": ["原始碼", "報告"], "solver_format": fmt, "est_effort_h": 4, "hints": []}
            return "```json\n" + json.dumps(issue, ensure_ascii=False) + "\n```"
        if tag.startswith("solve"):
            fmt = "sv" if "solver_format=sv" in user else "py" if "solver_format=py" in user else "sp"
            return MOCK_SOLUTIONS[fmt]
        if tag.startswith("rtl"):
            return "```verilog name=sar_ctrl.v\n" + (TEMPLATES / "rtl_reference.v").read_text(encoding="utf-8") + "```"
        if tag.startswith("spice"):
            return ("```spice name=cdac.sp\n* RC settling self-test\nV1 in 0 DC 0 AC 1\nR1 in out 1k\nC1 out 0 159n\n.control\n"
                    "ac dec 50 10 100k\nmeas ac f3db_hz when vdb(out)=-3.0103\nquit\n.endc\n.end\n```")
        return f"# [mock] {tag}\n\n（mock 模式：不呼叫 LLM。這裡本來是 {tag} 的 LLM 撰寫內容。）\n"


# ───────────────────────── 多供應商 fallback ─────────────────────────
# 順序（可用 IC_PROVIDERS 改）：gemini → groq → openrouter → nvidia → zhipu → mistral
# 全部走 OpenAI 相容 /chat/completions，只用標準函式庫（urllib），不多裝套件。
# 沒設金鑰的供應商會被略過。額度用完（TPD/日請求數/402/401）→ 當天標記為耗盡，直接換下一家。
PROVIDERS = {
    "groq": dict(url="https://api.groq.com/openai/v1/chat/completions", key="GROQ_API_KEY",
                 model=("IC_MODEL", "openai/gpt-oss-120b"), gap=("IC_MIN_INTERVAL", 20.0), max_est=7500),
    "gemini": dict(url="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", key="GEMINI_API_KEY",
                   model=("GEMINI_MODEL", "gemini-3.8-flash,gemini-3.6-flash"), gap=("GEMINI_MIN_INTERVAL", 13.0), max_est=None),
    "openrouter": dict(url="https://openrouter.ai/api/v1/chat/completions", key="OPENROUTER_API_KEY",
                       model=("OPENROUTER_MODEL", "openrouter/free"), gap=("OPENROUTER_MIN_INTERVAL", 3.5), max_est=None,
                       daily_requests=("OPENROUTER_DAILY_REQUESTS", 45)),   # :free 帳號每日 50 次，留 5 次餘裕
    "mistral": dict(url="https://api.mistral.ai/v1/chat/completions", key="MISTRAL_API_KEY",
                    model=("MISTRAL_MODEL", "mistral-small-latest"), gap=("MISTRAL_MIN_INTERVAL", 1.2), max_est=None),
    # NVIDIA NIM（build.nvidia.com，需手機驗證；限速未公開）。模型名以 build.nvidia.com 模型頁顯示的為準，可用 NVIDIA_MODEL 覆寫
    "nvidia": dict(url="https://integrate.api.nvidia.com/v1/chat/completions", key="NVIDIA_API_KEY",
                   model=("NVIDIA_MODEL", "openai/gpt-oss-120b"), gap=("NVIDIA_MIN_INTERVAL", 3.0), max_est=None),
    # 智譜 BigModel（open.bigmodel.cn）GLM-4.7-Flash：免費、並發 1（本程式一次只發一個請求，剛好）
    "zhipu": dict(url="https://open.bigmodel.cn/api/paas/v4/chat/completions", key="ZHIPU_API_KEY",
                  model=("ZHIPU_MODEL", "glm-4.7-flash"), gap=("ZHIPU_MIN_INTERVAL", 2.0), max_est=None),
}
MULTI_MODEL = ("gemini", "nvidia", "zhipu")
DEFAULT_ORDER = "gemini,groq,openrouter,nvidia,zhipu,mistral"
STATE_FILE = STATE / "providers.json"


_CN_QUOTA_HINTS = ("余额不足", "餘額不足", "已达到使用上限", "已達到使用上限", "额度已用完", "額度已用完", "\"code\":\"1113\"", "\"code\":\"1308\"", "\"code\":\"1310\"")


class ProviderExhausted(Exception):
    """該供應商今天不能再用（額度/帳務/金鑰），本日內不再嘗試。"""


class ProviderError(Exception):
    """這次呼叫失敗（暫時性），改試下一家，但不標記耗盡。"""


def _http_post(url: str, headers: dict, payload: dict, timeout: float = 120.0) -> tuple[int, dict, str]:
    """回傳 (status, headers, body)。獨立成函式，測試時可置換。"""
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "ic-tapeout-2day/1.0", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, {}, f"network: {e}"


def _retry_after(headers: dict, body: str) -> float:
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return float(v)
            except ValueError:
                pass
    m = re.search(r"try again in\s+(?:(\d+)h)?(?:(\d+)m(?!s))?(?:([0-9.]+)s)?", body)
    if m and any(m.groups()):
        h, mi, sec = (float(x) if x else 0.0 for x in m.groups())
        return h * 3600 + mi * 60 + sec
    return 30.0


_DAILY_HINTS = ("tokens per day", "per day", "daily", "free-models-per-day", "quota", "resource_exhausted",
                "insufficient", "billing", "credit", "exceeded your current")


def explain_auth_failure(name: str, status: int, low: str) -> str:
    """把 401/403 講清楚是哪一種，報告裡看到就知道該做什麼（而不是以為是額度用完）。"""
    if name == "gemini" and ("free tier is not available" in low or "denied access" in low or "restricted" in low):
        return ("gemini 專案被限制：Google 判定此專案不可使用免費層（403）。處理：在 AI Studio 對該專案設定計費（Tier 1，注意費用與預算上限），"
                "或改用另一個可用免費層的專案的 key，或改用 OpenRouter / Mistral 備援")
    if status == 400 or "api key" in low:
        return f"{name} API key 無效或為空（{status}）：請重新貼上 Secret（前後不可有空白/換行）"
    return f"{name} 金鑰無權限（{status}）：請確認 key、專案權限與帳務狀態"


class Provider:
    def __init__(self, name: str, model: str | None = None):
        c = PROVIDERS[name]
        self.name, self.url = name, c["url"]
        self.key = os.environ.get(c["key"], "").strip()
        self.model = model or (os.environ.get(c["model"][0], "").strip() or c["model"][1]).split(",")[0].strip()
        self.uid = f"{name}:{self.model}" if name in MULTI_MODEL else name      # Gemini 免費額度「每個模型各自計算」，所以每個模型各自記耗盡
        self.gap = float(os.environ.get(c["gap"][0], "") or c["gap"][1])
        self.max_est = c["max_est"]
        d = c.get("daily_requests")
        self.daily_requests = int(os.environ.get(d[0], "") or d[1]) if d else None
        self._last = 0.0
        self.finish = ""
        self.empty_streak = 0       # 本次執行內連續「空回應」次數：推理型模型每次都吃光額度時，不要每次呼叫都再燒一輪
        self._auto_ctk = False

    @property
    def configured(self) -> bool:
        return bool(self.key)

    def call(self, system: str, user: str, max_tokens: int, state: dict) -> tuple[str, int]:
        if self.daily_requests is not None and state["calls"].get(self.name, 0) >= self.daily_requests:
            raise ProviderExhausted(f"{self.name} 今日請求數已達上限 {self.daily_requests}")
        if self.empty_streak >= 2:
            raise ProviderError(f"{self.name}/{self.model}: 本次執行已連續 {self.empty_streak} 次空回應（思考吃光額度），暫時略過")
        payload = {"model": self.model, "temperature": 0.3, "max_tokens": max_tokens,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if self.name == "gemini":     # 思考型模型會吃掉輸出額度，預設用 low
            payload["reasoning_effort"] = os.environ.get("GEMINI_REASONING", "low")
        if self.name == "groq" and self.model.startswith(("openai/gpt-oss", "qwen/")):
            payload["reasoning_effort"] = os.environ.get("IC_REASONING", "low")   # 推理太長會把 max_tokens 吃光 → 內容為空
        if self.name == "zhipu" and os.environ.get("ZHIPU_THINKING", "disabled").strip():
            payload["thinking"] = {"type": os.environ.get("ZHIPU_THINKING", "disabled").strip()}   # 關閉思考，避免吃光 max_tokens；設成空字串則不送此欄位
        if self.name == "nvidia":
            # NVIDIA 上的免費模型多為推理型：思考會先吃輸出額度（content 為空、finish=length）→ 預設至少給 4500，省去「空回應再加倍重試」的浪費
            payload["max_tokens"] = max(payload["max_tokens"], int(os.environ.get("NVIDIA_MIN_TOKENS", "") or 4500))
            extra = os.environ.get("NVIDIA_EXTRA_BODY", "").strip()      # 選用：JSON，併入請求（例如該模型 API Reference 上關閉/限制思考的參數）
            if extra:
                try:
                    payload.update(json.loads(extra))
                except ValueError:
                    print("[llm] NVIDIA_EXTRA_BODY 不是合法 JSON，已忽略", file=sys.stderr)
            # Nemotron 3.5 Super VL 預設會長篇思考並吃光 max_tokens（content 為空）；NVIDIA 文件：chat_template_kwargs.enable_thinking=false 可關閉。
            # NVIDIA_THINKING=on 可改回開啟。不要用 thinking_token_budget（文件說達到預算時 content 會是空的）
            if "nemotron" in self.model.lower() and "chat_template_kwargs" not in payload and os.environ.get("NVIDIA_THINKING", "off").strip().lower() != "on":
                payload["chat_template_kwargs"] = {"enable_thinking": False}
                self._auto_ctk = True
        headers = {"Authorization": f"Bearer {self.key}"}
        if self.name == "openrouter":
            headers.update({"X-Title": "ic-tapeout-2day"})
        last = ""
        for attempt in range(4):
            wait = self._last + self.gap - time.time()
            if wait > 0:
                time.sleep(wait)
            status, hdr, body = _http_post(self.url, headers, payload)
            self._last = time.time()
            low = body.lower()
            if self.daily_requests is not None:      # 失敗的請求 OpenRouter 也算次數
                state["calls"][self.name] = state["calls"].get(self.name, 0) + 1
            if status == 200:
                try:
                    j = json.loads(body)
                    ch0 = j["choices"][0]
                    text = (ch0["message"].get("content") or "").strip()
                    tok = int((j.get("usage") or {}).get("total_tokens") or 0)
                except (ValueError, KeyError, IndexError, TypeError) as e:
                    raise ProviderError(f"{self.name}: 回應格式異常 {e}") from e
                if not text:
                    if ch0.get("finish_reason") == "length" and payload["max_tokens"] < 6000:
                        payload["max_tokens"] = min(payload["max_tokens"] * 2, 6000)   # 推理吃光輸出額度：加倍重試一次
                        print(f"[llm] {self.name}: 內容為空（finish=length），max_tokens 加倍為 {payload['max_tokens']} 重試", file=sys.stderr)
                        continue
                    self.empty_streak += 1
                    raise ProviderError(f"{self.name}: 空回應（finish={ch0.get('finish_reason')}，可能思考吃光 max_tokens）")
                self.empty_streak = 0
                self.finish = ch0.get("finish_reason") or ""
                return text, tok
            last = f"{self.name} HTTP {status}: {body[:200]}"
            if status in (401, 403) or (status == 400 and "api key" in low and "valid" in low):
                raise ProviderExhausted(explain_auth_failure(self.name, status, low))
            if status == 404:
                raise ProviderExhausted(f"{self.name}/{self.model} 找不到此模型（404）；請檢查 GEMINI_MODEL 名稱")
            if status == 402:
                raise ProviderExhausted(f"{self.name} 額度/帳務不足（402）")
            if status == 400 and "thinking" in payload and "thinking" in low:     # 該模型不認 thinking 欄位 → 去掉重試一次
                payload.pop("thinking")
                continue
            if status == 400 and self._auto_ctk and "chat_template_kwargs" in payload:    # 自動加的 chat_template_kwargs 被拒 → 去掉重試一次
                payload.pop("chat_template_kwargs"); self._auto_ctk = False
                continue
            if any(h in body for h in _CN_QUOTA_HINTS):                              # 智譜等：餘額不足／用量上限常以 429 回傳
                raise ProviderExhausted(f"{self.name} 餘額或用量上限已達：{body[:120]}")
            if status == 429:
                w = _retry_after(hdr, body)
                per_min = any(h in low for h in ("per minute", "perminute", "per second", "rpm", "tpm")) and "per day" not in low and "perday" not in low
                if (not per_min and any(h in low for h in _DAILY_HINTS)) or w > 120:
                    raise ProviderExhausted(f"{self.name} 額度用完：{body[:120]}")
                time.sleep(min(w + 1, 90))
                continue
            if status in (400, 413, 404, 422):
                raise ProviderError(last)
            time.sleep(5 * (attempt + 1))              # 5xx / 網路錯誤
        raise ProviderError(last or f"{self.name} 重試用盡")


class FallbackLLM:
    """依序嘗試 provider；耗盡的供應商當天不再嘗試（記在 state/providers.json）。
    Ledger 仍是「該階段」的總預算閘門（不分供應商）；超過 → BudgetExceeded，不會往下換家（那是我們自己設的上限）。"""

    def __init__(self, ledger: Ledger, order: str | None = None):
        self.ledger = ledger
        names = [n.strip() for n in (order or os.environ.get("IC_PROVIDERS") or DEFAULT_ORDER).split(",") if n.strip()]
        bad = [n for n in names if n not in PROVIDERS]
        if bad:
            raise SystemExit(f"未知的 provider：{bad}（可用：{list(PROVIDERS)}）")
        self.providers = []
        for n in names:
            if n in MULTI_MODEL:    # GEMINI_MODEL / NVIDIA_MODEL / ZHIPU_MODEL 可用逗號列出多個模型：各自記耗盡，一個用完換下一個
                env, default = PROVIDERS[n]["model"]
                models = [m.strip() for m in (os.environ.get(env, "").strip() or default).split(",") if m.strip()]
                self.providers += [Provider(n, m) for m in models]
            else:
                self.providers.append(Provider(n))
        self.providers = [p for p in self.providers if p.configured]
        if not self.providers:
            raise SystemExit("沒有任何可用的 API 金鑰：請設 GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY / NVIDIA_API_KEY / ZHIPU_API_KEY / MISTRAL_API_KEY 之一（或加 --mock）")
        self.state = self._load()
        self.last_provider = ""
        self.last_model = ""
        self.last_finish = ""
        print("[llm] 供應商順序：" + " → ".join(p.uid for p in self.providers), file=sys.stderr)

    @staticmethod
    def _today() -> str:
        return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")

    @staticmethod
    def day_key(name: str) -> str:
        """各家額度的「一天」定義不同：Gemini 免費額度在太平洋時間午夜重置（台灣約 16:00/15:00），其餘用 UTC 日。"""
        if name.split(":")[0] == "gemini":
            try:
                from zoneinfo import ZoneInfo
                return _dt.datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
            except Exception:  # noqa: BLE001
                return (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=8)).strftime("%Y-%m-%d")
        return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")

    def _is_dead(self, name: str) -> str:
        d = self.state["dead"].get(name)
        if isinstance(d, dict):
            return d["why"] if d.get("day") == self.day_key(name) else ""
        return d or ""          # 舊格式（純字串）：沿用「UTC 當天有效」

    def _load(self) -> dict:
        s = rw_json(STATE_FILE, {}) or {}
        if s.get("date") != self._today():
            keep = {k: v for k, v in (s.get("dead") or {}).items() if isinstance(v, dict) and v.get("day") == self.day_key(k)}   # 例如 gemini 的太平洋日尚未換日
            s = {"date": self._today(), "dead": keep, "calls": {}, "tokens": {}}
        for k in ("dead", "calls", "tokens"):
            s.setdefault(k, {})
        return s

    def _save(self) -> None:
        wjson(STATE_FILE, self.state)

    def complete(self, system: str, user: str, max_tokens: int = 2000, tag: str = "", compact: str | None = None) -> str:
        est = (len(system) + len(user)) // 2 + max_tokens
        self.ledger.check(est)
        errors: list[str] = []
        for p in self.providers:
            why = self._is_dead(p.uid)
            if why:
                errors.append(f"{p.uid}: 今日已耗盡（{why}）")
                continue
            u, mt = user, max_tokens
            if p.max_est and est > p.max_est:
                # 超過單次上限：先試著縮小 max_tokens；還不夠就改用精簡版 prompt（呼叫端提供，例如拿掉範例庫），都不行才略過
                base = (len(system) + len(u)) // 2
                if base + 1800 <= p.max_est:
                    mt = p.max_est - base
                elif compact is not None and (len(system) + len(compact)) // 2 + 1800 <= p.max_est:
                    u = compact
                    mt = min(max_tokens, p.max_est - (len(system) + len(u)) // 2)
                    print(f"[llm] {p.name}: prompt 過大，改用精簡版 prompt（{len(user)}→{len(u)} 字元）", file=sys.stderr)
                else:
                    errors.append(f"{p.name}: 預估 {est} tokens 超過單次上限 {p.max_est}，略過")
                    continue
            try:
                text, tok = p.call(system, u, mt, self.state)
            except ProviderExhausted as e:
                scope = [q for q in self.providers if q.name == p.name] if ("專案被限制" in str(e) or "API key 無效" in str(e) or "金鑰無權限" in str(e)) else [p]
                for q in scope:           # 專案/金鑰層級的問題：同一家的所有模型一起標記，不要每個模型各浪費一次呼叫
                    self.state["dead"][q.uid] = {"why": str(e)[:160], "day": self.day_key(q.uid)}
                self._save()
                errors.append(str(e))
                print(f"[llm] {tag}: {e} → 換下一家", file=sys.stderr)
                continue
            except ProviderError as e:
                errors.append(str(e))
                print(f"[llm] {tag}: {e} → 換下一家", file=sys.stderr)
                self._save()
                continue
            tok = tok or est
            self.state["tokens"][p.uid] = self.state["tokens"].get(p.uid, 0) + tok
            self._save()
            self.ledger.charge(tok)
            self.last_provider = p.name
            self.last_model = p.model
            self.last_finish = getattr(p, "finish", "")
            print(f"[llm] {tag}: {p.name}/{p.model} 完成（{tok} tokens）", file=sys.stderr)
            return text
        raise BudgetExceeded("所有 LLM 供應商皆不可用／額度用完：" + "；".join(errors))


GroqLLM = FallbackLLM    # 舊名稱相容


def get_llm(mock: bool, ledger: Ledger):
    return MockLLM() if mock else FallbackLLM(ledger)
