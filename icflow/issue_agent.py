"""issue_generator_agent：產生「可驗證」的 IC 設計難題（analog / digital / mixed / rf）。

兩種模式
  auto : 由 agent 自主出題（主題庫輪替 + 不重複 + 難度下限）
  user : 使用者給規格（自由文字或 YAML），agent 補齊 corner / 驗收 / 陷阱；使用者的數值一律保留，不得被改動

品質把關（程式做，不信任 LLM 自我宣稱）：
  schema 完整性、規格量化、數值合理範圍、ENOB↔SNDR 等一致性、驗收指標必須對應 spec 名稱、難度下限、
  陷阱≥2、corner≥3、不與近 N 題重複；user 模式：使用者數值必須原樣出現在 specs。
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

from .common import ROOT, wjson
from .ledger import BudgetExceeded

DOMAINS = ["analog", "digital", "mixed", "rf"]
ISSUES = ROOT / "issues"
THEMES = Path(__file__).resolve().parents[1] / "config" / "issue_themes.yaml"
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")

PLAUSIBLE = {  # 名稱 regex → (下限, 上限)；只擋明顯不合理，不替使用者決定好壞
    r"pm_deg$": (20, 90), r"gain_db$": (-20, 140), r"enob(_bits)?$": (1, 16), r"sndr_db$": (6, 100), r"snr_db$": (6, 120),
    r"psrr\w*_db$": (0, 120), r"nf_db$": (0, 15), r"s11_db$": (-60, 0), r"s22_db$": (-60, 0), r"iip3_dbm$": (-40, 40),
    r"efficiency_pct$": (0, 100), r"_pct$": (0, 1000), r"inl_lsb$": (0, 16), r"dnl_lsb$": (0, 16),
    r"phase_noise_dbc\w*$": (-190, -40), r"vout_v$": (0, 5), r"vref_v$": (0, 5), r"tc_ppm$": (0, 2000),
    r"temp_?coeff": (5, 300),      # 帶隙/參考電壓溫漂（ppm/°C）：level-1 開源模型下 <5 幾乎不可能（含修調也難），出這種題只會讓 agent 白跑
}
SCHEMA_KEYS = ["title", "domain", "theme", "scenario", "difficulty", "process_assumption", "specs", "corners", "constraints",
               "tradeoffs", "pitfalls", "acceptance", "deliverables", "solver_format"]

SYSTEM = """你是資深 IC 設計技術主管，負責出「難題」(design challenge) 給設計團隊。情境是 GPU / AI 加速器等級的高速、高整合晶片
（例如 NVLink 類 SerDes、HBM 類記憶體介面、GPU 核心電源、2GHz+ 時脈、多時脈域互連）。規格數值必須物理上合理，
但是虛構的，不得宣稱是任何公司的真實產品規格。
輸出只能是「一個」```json 區塊（不要其他文字），欄位：
title, domain(analog|digital|mixed|rf), theme, scenario(3~5 行：晶片情境與為什麼難), difficulty(1~5 整數), process_assumption,
specs[{name(snake_case，含單位後綴如 _db/_mv/_ns), op(>=|<=|between), target(數字；between 用 [lo,hi]), unit, cond(量測條件)}] 至少 4 條且至少 2 條彼此取捨,
corners[至少 3 個 PVT/條件字串], constraints[硬限制，如面積/功耗/電源/腳位], tradeoffs[關鍵取捨說明], pitfalls[至少 2 個常見失敗模式],
acceptance{tool(ngspice|iverilog|python), testbench_sketch（只用文字描述量測想法，不要寫 ngspice/Verilog 語法或指令）, metrics[必須是 specs 的 name]}, deliverables[], solver_format(sp|sv|py), est_effort_h(數字), hints[0~2 條，可空]。
規格要物理可達（例：帶隙參考電壓的溫漂 10~50 ppm/°C、PSRR 40~80 dB；別出 0.5 ppm/°C、±10 µV 這類做不到的數字）；spec 名稱只能用 a-z0-9_（不可有 µ）；acceptance.tool 要和 solver_format 一致（sp→ngspice）；用 iverilog/sv 的題只能出「可由事件模擬計數」的指標（週期、鎖定時間、頻率誤差、錯誤率、吞吐），不可出雜訊/相位雜訊/抖動 rms/dB 類，類比/RF 題不可用 cycles 當單位（改用 us/ns）；也不可出時脈頻率(MHz/GHz)、MTBF、ns/ps 級延遲；延遲請用「週期數(cycles)」、可靠度用「錯誤筆數==0」、頻率類改成「頻率比/鎖定週期數/頻率誤差 ppm（以模擬時間計）」。\n難度要真的難：規格之間要互相拉扯（不能每項都輕鬆達成），且必須能用開源工具（ngspice/iverilog/python）在 10 分鐘內驗收。簡潔：整個 JSON 控制在 900 tokens 內。"""


# ------------------------------------------------------------------ helpers
def load_themes() -> dict:
    return yaml.safe_load(THEMES.read_text(encoding="utf-8"))


def history() -> list[dict]:
    p = ISSUES / "history.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _tok(s: str) -> set:
    return set(re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", s.lower()))


def similar(a: str, b: str) -> float:
    x, y = _tok(a), _tok(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def pick_theme(domain: str | None, hist: list[dict]) -> tuple[str, dict]:
    """沒指定 domain → 選最久沒出的 domain；再選該 domain 最久沒用過的主題。"""
    themes = load_themes()
    if not domain:
        last = {d: max([i for i, h in enumerate(hist) if h["domain"] == d], default=-1) for d in DOMAINS}
        domain = min(DOMAINS, key=lambda d: last[d])
    def last_used(x: dict) -> int:      # 舊紀錄的 theme 是 LLM 改寫過的字串，不一定等於種子：用相似度/關鍵字模糊比對
        key = x["theme"]
        return max([i for i, h in enumerate(hist) if h["domain"] == domain and (h["theme"] == key or similar(h["theme"], key) > 0.45 or similar(h.get("title", ""), key) > 0.45)], default=-1)
    t = min(themes[domain], key=last_used)
    return domain, t


def parse_json_block(text: str) -> dict:
    m = re.search(r"```json\s*(.*?)```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
    if not m:
        raise ValueError("找不到 JSON 區塊")
    return json.loads(m.group(1))


# ---------------------------------------------------------------- validation
LIST_FIELDS = ("corners", "constraints", "tradeoffs", "pitfalls", "deliverables", "hints")


def _as_str(x) -> str:
    if isinstance(x, dict):
        return "；".join(f"{k}: {_as_str(v)}" for k, v in x.items())
    if isinstance(x, (list, tuple)):
        return "、".join(_as_str(v) for v in x)
    return str(x)


def normalize(issue: dict) -> dict:
    """真實 LLM 常把清單欄位寫成字串或 dict（如 constraints:{area:..,power:..}）→ 一律轉成 list[str]。就地修改，可重複呼叫。"""
    for k in LIST_FIELDS:
        v = issue.get(k)
        if v is None or v == "":
            continue
        if isinstance(v, dict):
            v = [f"{a}: {_as_str(b)}" for a, b in v.items()]
        elif isinstance(v, str):
            v = [x.strip(" -•\t") for x in v.splitlines() if x.strip(" -•\t")] or [v]
        elif isinstance(v, (list, tuple)):
            v = [_as_str(x) for x in v]
        else:
            v = [str(v)]
        issue[k] = v
    rename = {}
    for sp in issue.get("specs") or []:         # spec 名稱：µ→u、轉小寫、非英數底線 → _（LLM 常寫出 quiescent_current_µa）
        if isinstance(sp, dict) and isinstance(sp.get("name"), str):
            new = re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "_", sp["name"].strip().lower().replace("µ", "u").replace("μ", "u"))).strip("_")
            if new and new != sp["name"]:
                rename[sp["name"]] = new
                sp["name"] = new
    for sp in issue.get("specs") or []:
        if isinstance(sp, dict) and sp.get("op") in ("==", "=", "=="):   # 等式規格 → ±1% 區間（原始值保留在 cond）
            t = sp.get("target")
            if isinstance(t, (int, float)) and not isinstance(t, bool):
                tol = abs(t) * 0.01 or 0.01
                sp["cond"] = f"{sp.get('cond', '')}（原規格 == {t} {sp.get('unit', '')}，判定容許 ±1%）".strip()
                sp["op"], sp["target"] = "between", [round(t - tol, 6), round(t + tol, 6)]
    if "scenario" in issue and not isinstance(issue["scenario"], str):
        issue["scenario"] = _as_str(issue["scenario"])
    acc = issue.get("acceptance")
    if isinstance(acc, dict):
        if isinstance(acc.get("metrics"), str):
            acc["metrics"] = [m.strip() for m in re.split(r"[,，、\s]+", acc["metrics"]) if m.strip()]
        if not isinstance(acc.get("testbench_sketch", ""), str):
            acc["testbench_sketch"] = _as_str(acc["testbench_sketch"])
        if isinstance(acc.get("metrics"), list):
            acc["metrics"] = [rename.get(m, m) for m in acc["metrics"]]
            names = [sp.get("name") for sp in issue.get("specs") or [] if isinstance(sp, dict)]
            acc["metrics"] += [n for n in names if n and n not in acc["metrics"]]      # 驗收指標必須涵蓋全部 spec，否則漏掉的 spec 永遠沒人量
        fmt = issue.get("solver_format")
        want = {"sp": "ngspice", "sv": "iverilog", "py": "python"}.get(fmt)
        if want and acc.get("tool") in ("ngspice", "iverilog", "python") and acc["tool"] != want:
            acc["tool"] = want                                                         # 工具必須與交付格式一致（sp 就是 ngspice）
    return issue


def validate(issue: dict, min_difficulty: int) -> list[str]:
    normalize(issue)
    e = []
    for k in SCHEMA_KEYS:
        if k not in issue or issue[k] in (None, "", []):
            e.append(f"缺欄位 {k}")
    if e:
        return e
    if issue["domain"] not in DOMAINS:
        e.append("domain 必須是 analog/digital/mixed/rf")
    if not isinstance(issue["difficulty"], int) or not 1 <= issue["difficulty"] <= 5:
        e.append("difficulty 必須是 1~5 整數")
    elif issue["difficulty"] < min_difficulty:
        e.append(f"difficulty={issue['difficulty']} 低於下限 {min_difficulty}（請出更難、規格更互相拉扯的題目）")
    if len(issue["specs"]) < 4:
        e.append("specs 至少 4 條")
    names = []
    for s in issue["specs"]:
        n = s.get("name", "")
        names.append(n)
        if not re.fullmatch(r"[a-z][a-z0-9_]*", n):
            e.append(f"spec 名稱 {n!r} 不是 snake_case")
        if s.get("op") not in (">=", "<=", "between"):
            e.append(f"{n}: op 必須是 >=、<= 或 between")
        t = s.get("target")
        if s.get("op") == "between":
            if not (isinstance(t, list) and len(t) == 2 and all(isinstance(x, (int, float)) for x in t) and t[0] < t[1]):
                e.append(f"{n}: between 需要 [lo, hi] 且 lo<hi")
        elif not isinstance(t, (int, float)) or isinstance(t, bool):
            e.append(f"{n}: target 必須是數字")
        suf = {"_mv": "mv", "_mw": "mw", "_uw": "uw", "_db": "db", "_dbm": "dbm", "_ghz": "ghz", "_mhz": "mhz", "_ns": "ns", "_ps": "ps", "_ua": "ua", "_ma": "ma"}
        for sx, un in suf.items():
            if n.endswith(sx) and s.get("unit") and str(s["unit"]).lower().replace("µ", "u") != un:
                e.append(f"{n}: 名稱後綴 {sx} 與 unit={s['unit']} 不一致（請改名或改單位）")
                break
        if not s.get("unit") and not n.endswith(("_bits", "_cycles", "_x")):
            e.append(f"{n}: 缺 unit")
        for pat, (lo, hi) in PLAUSIBLE.items():
            if re.search(pat, n):
                vals = t if isinstance(t, list) else [t]
                if any(isinstance(v, (int, float)) and not lo <= v <= hi for v in vals):
                    e.append(f"{n}: 目標 {t} 超出合理範圍 [{lo},{hi}]")
                break
    if len(set(names)) != len(names):
        e.append("spec 名稱重複")
    if len(issue["corners"]) < 3:
        e.append("corners 至少 3 個")
    if len(issue["pitfalls"]) < 2:
        e.append("pitfalls 至少 2 個")
    acc = issue["acceptance"]
    if acc.get("tool") not in ("ngspice", "iverilog", "python"):
        e.append("acceptance.tool 必須是 ngspice/iverilog/python")
    miss = [m for m in acc.get("metrics", []) if m not in names]
    if not acc.get("metrics") or miss:
        e.append(f"acceptance.metrics 必須對應 spec 名稱（不存在：{miss or '空'}）")
    if issue["solver_format"] not in ("sp", "sv", "py"):
        e.append("solver_format 必須是 sp/sv/py")
    if issue["solver_format"] == "sp" and str(issue.get("domain", "")).lower() in ("analog", "rf"):
        for sp in issue.get("specs") or []:
            if isinstance(sp, dict) and sp.get("name") and (re.search(r"cycles?$", str(sp["name"])) or str(sp.get("unit", "")).strip().lower() in ("cycle", "cycles")):
                e.append(f"{sp['name']}: 類比/RF 電路沒有時脈，「週期數」沒有明確定義；請改用時間單位（us/ns，例如 startup_time_us、settling_time_ns）")
    if issue["solver_format"] == "sp":
        for n in names:
            if re.search(r"phase_noise|^pn_|pnoise|_pn_", n):
                e.append(f"{n}: ngspice 沒有 PSS/pnoise，振盪器相位雜訊無法量測；請改成可由暫態量測的指標（振盪頻率、調諧範圍 %、振幅、起振時間、功耗、Kvco）")
            if re.search(r"jitter", n):
                e.append(f"{n}: ngspice 沒有暫態雜訊/PSS，無法量測抖動（只能用公式假算）；請改成可由 DC/AC/暫態直接量測的指標（鎖定週期數、控制電壓漣波、電流失配 %、Kvco 變化 % 等）")
    if issue["solver_format"] == "sv" or acc.get("tool") == "iverilog":
        for n in names:     # iverilog 是數位事件模擬器：量不到雜訊/相位雜訊/抖動 rms/dB 類類比指標，硬出這種題只會逼 agent 用公式假算
            if re.search(r"noise|dbc|jitter_rms|psrr|snr|sndr|thd|_dbm$|_db$|_db_per_hz", n):
                e.append(f"{n}: iverilog 無法量測類比/雜訊類指標；數位題請改用週期數、鎖定時間、頻率誤差、錯誤率、吞吐等可由事件模擬計數的指標（或改成 sp/py 題）")
        for sp in issue.get("specs") or []:
            if not isinstance(sp, dict) or not sp.get("name"):
                continue
            n, unit = str(sp["name"]), str(sp.get("unit", "")).strip().lower()
            if re.search(r"jitter", n):
                e.append(f"{n}: 抖動（ps/rms/週期抖動）在 RTL 事件模擬裡只是 testbench 自己加的雜訊/公式，不是電路量測；請改成可計數的指標（例如鎖定週期數、鎖定後相位誤差週期數、失鎖次數）")
            elif re.search(r"mtbf", n):
                e.append(f"{n}: MTBF 需要製程/亞穩態參數，iverilog 無法量測；請改成可計數的指標，例如「跨時脈域資料零遺失/零重複（錯誤筆數 == 0）」或「同步器級數」")
            elif re.search(r"(^|_)(freq|frequency|clk|clock)\w*_(mhz|ghz|hz)$|^(f|fmax|fclk)_?(mhz|ghz|hz)$", n) or unit in ("mhz", "ghz", "hz"):
                e.append(f"{n}: 時脈頻率只是 testbench 自己設定的參數（量它沒有意義），RTL 事件模擬也量不出 fmax；請改成「以週期數計」的指標（如 latency_cycles、吞吐 words_per_cycle、旗標餘裕 cycles、資料錯誤筆數）")
            elif re.search(r"(latency|delay|skew|setup|hold|propagation)\w*_(ns|ps)$", n) or (unit in ("ns", "ps") and re.search(r"latency|delay|skew|setup|hold|propagation", n)):
                e.append(f"{n}: 零延遲 RTL 模擬量不到真實 ns/ps 延遲；請改成以時脈週期數計（例如 {re.sub(r'_(ns|ps)$', '', n)}_cycles）")
    return e


def consistency_warnings(issue: dict) -> list[str]:
    """不擋題，只提醒：數字互相矛盾的地方。"""
    w, sp = [], {s["name"]: s for s in issue.get("specs", [])}
    def val(n):
        s = sp.get(n)
        if not s:
            return None
        t = s["target"]
        return sum(t) / 2 if isinstance(t, list) else t
    sndr, enob = val("sndr_db"), val("enob_bits")
    if sndr is not None and enob is not None and abs((sndr - 1.76) / 6.02 - enob) > 0.7:
        w.append(f"SNDR={sndr}dB 對應 ENOB≈{(sndr - 1.76) / 6.02:.2f}，與 enob_bits={enob} 不一致（ENOB=(SNDR−1.76)/6.02）")
    if "efficiency_pct" in sp and "pout_dbm" in sp and "pdc_mw" in sp:
        p = 10 ** (val("pout_dbm") / 10)
        if val("pdc_mw") and p / val("pdc_mw") * 100 < val("efficiency_pct") - 5:
            w.append("efficiency_pct 與 pout_dbm/pdc_mw 不自洽")
    return w


UNIT_NUM = re.compile(r"(?<![\w.])([-+]?\d+(?:\.\d+)?)\s*(?:dBc/Hz|dBc|dBm|dB|mV|µV|uV|V|mA|µA|uA|nA|A|ns|ps|fs|us|µs|ms|MHz|GHz|kHz|Hz|%|ppm|mW|µW|uW|W|fF|pF|nF|nH|pH|LSB|bit|deg|°|Gb/s|Gbps|GS/s|MS/s|mm2|um2|µm2)(?![A-Za-z])")


def user_numbers_ok(user_text: str, issue: dict) -> list[str]:
    """使用者文字中「帶單位」的數值，必須以相同數值出現在 specs（以浮點比較）。回傳缺漏的數字。"""
    have = {float(x) for x in NUM.findall(json.dumps(issue["specs"], ensure_ascii=False))}
    want = {m.group(1) for m in UNIT_NUM.finditer(user_text)}
    return sorted(w for w in want if float(w) not in have)


# ------------------------------------------------------------------ generate
def _prompt_auto(domain: str, theme: dict, hist: list[dict], feedback: str) -> str:
    recent = "；".join(h["title"] for h in hist[-6:]) or "（無）"
    u = (f"自主出題。domain={domain}\n主題種子：{theme['theme']}\n方向提示：{theme['hint']}\n建議驗證格式：{theme['fmt']}\n"
         f"最近出過的題目（不可重複或換湯不換藥）：{recent}\n")
    return u + (f"\n上一版未通過檢查，請修正：\n{feedback}\n" if feedback else "")


def _prompt_user(text: str, domain: str | None, feedback: str) -> str:
    u = (f"使用者提供規格，請整理成 issue 並補齊 corners / acceptance / pitfalls / tradeoffs。\ndomain 提示：{domain or '請依內容判斷'}\n"
         f"--- 使用者規格（原文） ---\n{text}\n--- 結束 ---\n"
         "規則：使用者給的每個數值都必須原樣放進 specs（不可改數值、不可省略）；規格之間若互相矛盾或不可能，仍照寫，並在 tradeoffs 指出矛盾。\n")
    return u + (f"\n上一版未通過檢查，請修正：\n{feedback}\n" if feedback else "")


def _user_specs_from_yaml(text: str):
    try:
        d = yaml.safe_load(text)
    except Exception:  # noqa: BLE001
        return None, None
    if isinstance(d, dict) and isinstance(d.get("specs"), list):
        return d["specs"], d.get("domain")
    return None, None


def generate(llm, mode: str, domain: str | None = None, user_text: str = "", min_difficulty: int = 4,
             date: dt.date | None = None, max_attempts: int = 3) -> dict:
    date = date or dt.date.today()
    hist = history()
    theme = None
    locked, ydomain = (None, None)
    if mode == "auto":
        domain, theme = pick_theme(domain, hist)
    else:
        locked, ydomain = _user_specs_from_yaml(user_text)
        domain = domain or ydomain
    def all_errs(iss: dict) -> list[str]:
        errs = validate(iss, 1 if mode == "user" else min_difficulty)
        if mode == "auto":
            for h in hist[-20:]:
                if similar(iss.get("title", ""), h["title"]) > 0.6:
                    errs.append(f"與既有題目「{h['title']}」過於相似")
                    break
        elif not locked:
            miss = user_numbers_ok(user_text, iss)
            if miss:
                errs.append(f"使用者提供的數值未原樣出現在 specs：{', '.join(miss)}")
        return errs

    feedback, last_err, issue = "", [], None
    for n in range(1, max_attempts + 1):
        prompt = _prompt_auto(domain, theme, hist, feedback) if mode == "auto" else _prompt_user(user_text, domain, feedback)
        try:
            txt = llm.complete(SYSTEM, prompt, max_tokens=2300, tag=f"issue#{n}")
            cand = parse_json_block(txt)
        except BudgetExceeded:
            raise
        except Exception as ex:  # noqa: BLE001
            feedback, last_err = f"輸出不是合法 JSON（{ex}）。請只輸出一個精簡的 json 區塊。", [str(ex)]
            continue
        if locked:
            cand["specs"] = locked                        # 使用者的結構化規格原封不動
        if mode == "auto" and domain:
            cand["domain"] = domain
            if theme:
                cand["theme"] = theme["theme"]        # 記錄種子主題（不是 LLM 改寫版），主題輪替才對得上
        issue = cand
        errs = all_errs(issue)
        if not errs:
            break
        feedback, last_err = "；".join(errs), errs
    if issue is None:
        raise RuntimeError("無法產生合法 issue：" + "；".join(last_err))
    errs = all_errs(issue)
    issue["source"] = mode
    issue["date"] = date.isoformat()
    issue["id"] = f"ISS-{date:%Y%m%d}-{len(hist) + 1:03d}"
    issue["warnings"] = consistency_warnings(issue) + ([f"未通過檢查（已用盡重試）：{'；'.join(errs)}"] if errs else [])
    issue["validated"] = not errs
    return issue


# -------------------------------------------------------------------- output
def render_md(i: dict) -> str:
    normalize(i)
    L = [f"# {i['id']}｜{i['title']}", "",
         f"- 領域：**{i['domain']}**｜主題：{i['theme']}｜難度：{'★' * i['difficulty']}{'☆' * (5 - i['difficulty'])}｜來源：{'agent 自主出題' if i['source'] == 'auto' else '使用者規格'}",
         f"- 製程/模型假設：{i['process_assumption']}｜驗收工具：`{i['acceptance']['tool']}`｜建議交付格式：`{i['solver_format']}`｜估計工時：{i.get('est_effort_h', '?')} h",
         f"- 檢查：{'✅ 通過程式檢查' if i['validated'] else '⚠️ 未完全通過檢查'}", "", "## 情境", i["scenario"], "",
         "## 規格（程式判定）", "| 名稱 | 條件 | 目標 | 單位 | 量測條件 |", "|---|---|---|---|---|"]
    for s in i["specs"]:
        L.append(f"| `{s['name']}` | {s['op']} | {s['target']} | {s.get('unit', '')} | {s.get('cond', '')} |")
    L += ["", "## PVT / 條件 corners", *[f"- {c}" for c in i["corners"]], "", "## 硬限制", *[f"- {c}" for c in i["constraints"]],
          "", "## 關鍵取捨", *[f"- {c}" for c in (i["tradeoffs"] if isinstance(i["tradeoffs"], list) else [i["tradeoffs"]])],
          "", "## 常見失敗模式（pitfalls）", *[f"- {c}" for c in i["pitfalls"]], "", "## 驗收",
          f"- 工具：`{i['acceptance']['tool']}`", f"- 測試台構想：{i['acceptance']['testbench_sketch']}",
          f"- 驗收指標（需以 `RESULT name = value` 輸出）：{', '.join(f'`{m}`' for m in i['acceptance']['metrics'])}",
          "", "## 交付物", *[f"- {d}" for d in i["deliverables"]]]
    if i.get("hints"):
        L += ["", "<details><summary>提示（想自己挑戰就先別看）</summary>", "", *[f"- {h}" for h in i["hints"]], "", "</details>"]
    if i["warnings"]:
        L += ["", "## ⚠️ 警示", *[f"- {w}" for w in i["warnings"]]]
    L += ["", "> 情境為 GPU/AI 加速器等級的**虛構**挑戰；規格值僅求物理合理，不是任何公司的真實產品規格。"]
    return "\n".join(L) + "\n"


def to_circuit_topic(i: dict) -> dict:
    normalize(i)
    """輸出成 daily-circuit-agent 的題庫格式（config/circuits.yaml 的 topics 項目）。"""
    return {"name": i["title"], "process": i["process_assumption"], "brief": "；".join(i["constraints"][:3]),
            "specs": [{"name": s["name"], "op": s["op"], "target": s["target"], "unit": s.get("unit", "")} for s in i["specs"]
                      if s["name"] in i["acceptance"]["metrics"]]}


def save(i: dict) -> Path:
    normalize(i)
    ISSUES.mkdir(parents=True, exist_ok=True)
    md = ISSUES / f"{i['id']}.md"
    md.write_text(render_md(i), encoding="utf-8")
    wjson(ISSUES / f"{i['id']}.json", i)
    wjson(ISSUES / f"{i['id']}.topic.json", to_circuit_topic(i))
    h = history()
    h.append({"id": i["id"], "title": i["title"], "theme": i["theme"], "domain": i["domain"], "date": i["date"]})
    wjson(ISSUES / "history.json", h)
    return md
