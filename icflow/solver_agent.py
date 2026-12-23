"""solver + verifier：讀 issue → LLM 寫解答 → 程式在多個情境（corner/seed）真跑 → 取最差情境判定 → 失敗回饋重試 → 報告。

驗收的可信度設計：
  - 數字只認「工具輸出」：sp 的 RESULT 必須來自 .meas / $&變數；sv 的 $display 必須印變數；py 必須由程式計算。
    原始碼含「RESULT name = 數字常數」會被視為作弊直接退回。
  - 多情境取最差：sp 以 3 組 PVT（改 .param VDD_SCALE 與 .temp）；sv/py 以 3 個 seed。
  - 判定全由程式完成；LLM 的文字宣稱（含註解）不算。
"""
from __future__ import annotations

import datetime as dt
import inspect
import re
import shutil
import tempfile
from pathlib import Path

from .common import ROOT, have, sh, wjson
from .ledger import BudgetExceeded
from . import library, golden
from .ngspice import BAN as BAN_SP, MEAS, RES

SOLUTIONS = ROOT / "solutions"
SCEN = {
    "sp": [("TT", 1.0, 27), ("SS_hot", 0.9, 125), ("FF_cold", 1.1, -40)],
    "sv": [("seed1", 1, None), ("seed2", 2, None), ("seed3", 3, None)],
    "py": [("seed1", 1, None), ("seed2", 2, None), ("seed3", 3, None)],
}
BAN_SV = re.compile(r"\$(system|fopen|fwrite|fdisplay|readmem|writemem|dumpfile|fscanf)|`include")
BAN_PY = re.compile(
    r"(?m)^\s*(import|from)\s+(os|sys|subprocess|socket|shutil|ctypes|requests|urllib|http|pathlib|importlib|multiprocessing)\b|\b(eval|exec|open|__import__|compile)\s*\("
)
# 只抓像「RESULT foo = 123」的硬寫常數，避免誤殺含格式字串或註解的列
LITERAL_RESULT = re.compile(r"(?im)^\s*(?://[^\n]*|[#*;][^\n]*|.*?\bRESULT\s+\w+\s*[=:]\s*[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*$)")
LITERAL_SV = re.compile(r'RESULT[^\n"]*"\s*,\s*[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*\)')


def const_results(src: str) -> list[str]:
    """py：RESULT 印出的變數若整份程式只被指定過數字常數（沒有任何計算），回傳其名稱。"""
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    assigns, printed = {}, set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Assign):
            for t in nd.targets:
                if isinstance(t, ast.Name):
                    assigns.setdefault(t.id, []).append(
                        isinstance(nd.value, ast.Constant) and isinstance(nd.value.value, (int, float))
                    )
        elif isinstance(nd, ast.AugAssign) and isinstance(nd.target, ast.Name):
            assigns.setdefault(nd.target.id, []).append(False)
        elif isinstance(nd, ast.JoinedStr):
            head = "".join(v.value for v in nd.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
            if "RESULT" in head:
                for v in nd.values:
                    if isinstance(v, ast.FormattedValue):
                        for x in ast.walk(v.value):
                            if isinstance(x, ast.Name):
                                printed.add(x.id)
    return sorted(n for n in printed if n in assigns and all(assigns[n]))


def literal_lines(src: str, *pats) -> str:
    """列出含硬寫數字的 RESULT 行（行號＋內容），讓模型知道改哪裡。"""
    out = []
    for n, line in enumerate(src.splitlines(), 1):
        t = line.replace('"%f"', '"').replace('"%0d"', '"').replace('"%g"', '"')
        if any(p.search(line) or p.search(t) for p in pats):
            out.append(f"第 {n} 行：{line.strip()[:90]}")
    return "；".join(out[:4])


LIT_FIX = (
    "（RESULT 後面必須印『變數/量測值』，不可是數字字面量；結構性參數請先 `localparam/integer NAME = N;` 再印 NAME，"
    "但仍需用電路行為算出，不可把設計值當量測值）"
)
EXT = {"sp": ".sp", "sv": ".sv", "py": ".py"}

SYSTEM_HEAD = """你是資深 IC 設計工程師，要解一道設計難題 issue，並讓解答被工具驗收。只輸出一個 fenced code block（外加最多 5 行註解說明設計）。
規則依 solver_format：
"""
RULES = {
    "sp": """- sp（ngspice）：```spice name=solution.sp。第一行請放標題註解（`* title`）。網表需含「各恰好一行」`.param VDD_SCALE=1.0` 與 `.temp 27`（驗收程式會改它們跑 SS_hot/FF_cold 三個 corner；
  電源電壓請乘 VDD_SCALE，且運算式必須放在大括號內，例如 `Vdd vdd 0 DC {1.8*VDD_SCALE}`，不可寫 `DC 1.8*VDD_SCALE`；純 VCVS/被動電路沒有電源也可以完全不用電源）。模型內嵌，不得 .include 外部檔、shell/write/plot。量測以 `meas` 直接用 spec 名稱當名稱，或 `echo "RESULT name = $&var"`（必須來自變數，不得寫數字）。.control 結尾 quit。元件名稱不可重複（SPICE 不分大小寫，例如 RL 與 rl 視為同一個；差分負載請用 RLp、RLn）。
  注意：`.ic` / `.nodeset` 必須寫在 `.control` 之外；避免在 `while` 迴圈內連續 `run` + `meas` 串接同名向量。
""",
    "sv": """- sv（iverilog -g2012）：```systemverilog name=solution.sv（可多個區塊：設計 + 自檢 testbench module tb）。tb 需有 `parameter SEED = 1;` 並用它初始化隨機：先 `integer seed; initial seed = SEED;`，之後一律 `$urandom(seed)`（括號內必須是 integer 變數，**不可直接寫 parameter/常數**）；
  註解請用簡短英文、整份檔案盡量 ≤300 行（過長會被截斷而整輪作廢）；結尾 $finish；用 $display("RESULT name = %f", var) 輸出（var 是變數，不得寫數字常數）。

iverilog -g2012 的限制：不要用 class/queue/動態陣列/randomize()/SVA/`iff`；`wire` 不可在 `always`/`initial` 內賦值，避免多重驅動造成 unresolved wires；每個 `begin` 要有 `end`，宣告放在區塊開頭。
""",
    "py": """- py（純標準函式庫，不得 import os/sys/subprocess/網路；不得 open/eval/exec）：```python name=solution.py。
  請以 `SEED = 1` 開頭並用 random.Random(SEED)。結果用 print(f"RESULT {name} = {value}") 印出（value 由計算得到）。
""",
}
SYSTEM_TAIL = """所有 acceptance.metrics 都必須輸出，名稱完全一致（例如 spec 叫 f3db_khz，就必須印 `RESULT f3db_khz = ...`，不可縮寫成 f3db）。不得硬寫答案數字；真的用電路/演算法算出來。

"""
SP_CHEAT = """元件模型：BJT 寫 `.model QN NPN (IS=1e-15 BF=150 VAF=100)`；MOS 寫 NMOS/PMOS LEVEL=1。
振盪器：若 vamp 為 0 則沒有振盪，先確保真的振盪。
ngspice 量測慣用法（.meas 裡沒有 mag()，dB 用 vdb()、振幅用 vm()、相位用 vp()）：
  - AC：先 `run`，再用 `meas ac ...` 與 `let` 算衍生值，最後 `echo "RESULT name = $&var"`。
  - 暫態：確認 `.tran` 視窗與 `rise=` 次數存在，避免 `out of interval` 連鎖清空後續 `RESULT`。
  - `.param` 不可直接放進 `.control` 的 `let`，請用 `Vsc sc 0 DC {VDD_SCALE}` 與 `v(sc)`。
  - 指數用 `^`，不用 `**`；`.noise` 的電源名稱必須與網表實際來源一致。
"""


def system_for(fmt: str) -> str:
    return SYSTEM_HEAD + RULES[fmt] + SYSTEM_TAIL + (SP_CHEAT if fmt == "sp" else "")


SYSTEM = SYSTEM_HEAD + "".join(RULES.values()) + SYSTEM_TAIL + SP_CHEAT

CTRL_WORDS = {
    "let", "run", "meas", "measure", "echo", "print", "plot", "set", "unset", "quit", "tran", "ac", "op", "dc", "noise", "reset",
    "alter", "altermod", "save", "if", "else", "end", "while", "foreach", "repeat", "destroy", "remcirc", "source", "write",
    "wrdata", "display", "setplot", "sens", "pz", "tf", "disto", "fourier", "spec", "shell", "cd", "stop", "step", "resume",
    "rusage", "status", "trace", "iplot", "linearize", "diff", "define", "undefine", "compose", "cross", "option", "options",
}


def dup_devices(src: str) -> list[str]:
    seen: dict[tuple, int] = {}
    dups, scope, ctrl = [], "", False
    for n, line in enumerate(src.splitlines(), 1):
        t = line.strip()
        low = t.lower()
        if low.startswith(".control"):
            ctrl = True
        elif low.startswith(".endc"):
            ctrl = False
        elif low.startswith(".subckt"):
            scope = low.split()[1] if len(low.split()) > 1 else "?"
        elif low.startswith(".ends"):
            scope = ""
        if ctrl or not t or t[0] in "*.+;$":
            continue
        name = low.split()[0]
        if name in CTRL_WORDS or not re.match(r"[a-z]", name[0]) or (len(low.split()) > 2 and low.split()[2] == "="):
            continue
        if (scope, name) in seen:
            dups.append(f"{name}（第 {seen[(scope, name)]} 行與第 {n} 行）")
        else:
            seen[(scope, name)] = n
    return dups


MODEL_TYPES = {"npn", "pnp", "nmos", "pmos", "d", "r", "c", "l", "sw", "csw", "njf", "pjf", "nmf", "pmf", "urc", "ltra", "vdmos"}


def ngspice_hint(log: str) -> str:
    out = []
    m = re.search(r"Error on line[^\n]*\n\s*(.+)\n\s*(.+)", log)
    if m:
        out.append(f"ngspice 錯誤行：「{m.group(1).strip()}」→ {m.group(2).strip()}")
    errs = [l.strip() for l in log.splitlines() if l.strip().startswith(("Error:", "Error "))]
    errs = [e for e in dict.fromkeys(errs) if not e.startswith("Error on line")]
    if errs:
        out.append("ngspice 訊息：" + " | ".join(errs[:4]))
    nv = re.findall(r"Note: (\w+): has no value", log)
    if nv:
        out.append(f"電源 {', '.join(dict.fromkeys(nv))} 沒有設定值（AC 分析的輸入源要寫成 `Vin in 0 DC 0 AC 1`）")
    if "measure limited to tran, dc, sp, or ac analysis" in log:
        out.append("沒有任何分析結果可供 meas：網表必須有 .ac/.tran 指令，且 .control 內要先 `run`")
    if re.search(r"model type mismatch|unrecognized parameter \(bjt\)", log):
        out.append("`.model` 類型寫錯：BJT 必須是 `.model QN NPN (...)`，不是 `.model npn bjt`")
    sm = re.findall(r"singular matrix:\s*check node (\S+)", log)
    if sm:
        out.append(f"singular matrix（節點 {', '.join(dict.fromkeys(sm))}）：缺少直流路徑到地或被浮接")
    if re.search(r"vector \w*vdd_scale\w* is not available|vector \w+ is not available or has zero length", log, re.I):
        out.append("`.control` 的 let 用了 .param 變數或不存在的向量：改用 `Vsc sc 0 DC {VDD_SCALE}` → `v(sc)`，並確認向量存在")
    if "PPerror" in log or re.search(r'RHS ".*\*\*', log):
        out.append("運算式 syntax error：ngspice 不接受 `**`，次方請寫 `^`")
    if re.search(r"find\(AT\) : out of interval|measure\s+\S+\s+find\(AT\)", log):
        out.append("`meas ... find ... at=<頻率>` 超出掃描範圍，請調整 `.ac` 區間或量測頻率")
    if re.search(r"\.ic: no such command|ic: no such command", log):
        out.append("`.ic` 是網表敘述，不能寫在 `.control ... .endc` 裡；請移到 `.tran` 之前或改用 `.nodeset`")
    if re.search(r"trouble with (nm|pm|q)-instance\s+\w+", log, re.I):
        out.append("電晶體初始點不收斂：檢查汲極/源極/基極接法、避免與尾電流源衝突，並確認偏置與補償")
    tt = re.search(r"Timestep too small.*?trouble with ([^\n]+)", log, re.S)
    if tt or "run simulation(s) aborted" in log:
        out.append(f"暫態在起始時間點不收斂（{tt.group(1).strip() if tt else '某元件'}）：改用斜坡電源、啟動電阻與合理 `.options`")
    br = re.search(r'Timestep too small; time = ([-+.\deE]+), timestep = [-+.\deE]+: trouble with node "([^"]*#branch)"', log)
    if br:
        out.append(f"暫態在 t={br.group(1)} s 失敗（{br.group(2)}）：理想 VCVS 需加輸出阻抗/補償電容並先印出 op/dc/ac 的 RESULT")
    mf = list(dict.fromkeys(re.findall(r"meas \w+ (\w+) .*?failed", log)))
    if mf:
        out.append(f"根因：這些 meas 失敗了：{', '.join(mf[:6])}；先讓這些 meas 成功，避免後續 let/RESULT 連鎖失效")
    if re.search(r"Unable to assign to unresolved wires", log):
        out.append("iverilog「Unable to assign to unresolved wires」：檢查 `wire` 是否被程序式賦值或多重驅動")
    if re.search(r"RESULT \w+ =\s*$", log, re.M):
        out.append("RESULT 的值是空的＝對應的 meas 失敗或向量未建立")
    if not out:
        return ""
    return "；".join(out) + "。"


MEAS_HINT = {
    "rf_freq": "（頻率：對輸出做 tran 後用 meas 量相鄰上升緣時間差取倒數，或 `fft` 找峰值頻率）",
    "lo_freq": "（LO 頻率同理：量 LO 節點的週期）",
    "iip3": "（IIP3：雙音 tran → `fft` 取基頻與 2f1-f2 的幅度外插）",
    "noise_figure": "（NF：`.noise` 分析取輸出雜訊與增益）",
    "nf": "（NF：用 `.noise` 分析）",
}


def static_checks(files: dict, fmt: str, metrics: list[str]) -> list[str]:
    e = []
    ext = EXT[fmt]
    main = [k for k in files if k.endswith(ext)]
    if not main:
        return [f"找不到 {ext} 檔案區塊"]
    src = "\n".join(files[k] for k in main)
    if fmt == "sp":
        if BAN_SP.search(src):
            e.append("網表含不允許的指令（shell/write/plot/外部 include 等）")
        if len(re.findall(r"(?im)^\s*\.param\s+VDD_SCALE\s*=\s*[-+]?[\d.]+\s*$", src)) != 1:
            e.append("需要恰好一行 `.param VDD_SCALE=1.0`")
        if len(re.findall(r"(?im)^\s*\.temp\s+[-+]?[\d.]+\s*$", src)) != 1:
            e.append("需要恰好一行 `.temp 27`")
        if LITERAL_RESULT.search(src):
            e.append("RESULT 行含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT) + "；請改用 meas / $&變數")
        for n, line in enumerate(src.splitlines(), 1):
            if re.match(r"(?i)\s*\.param\s+VDD_SCALE\s*=", line) or line.lstrip().startswith(("*", ";")):
                continue
            bare = re.sub(r"\{[^}]*\}|'[^']*'|\"[^\"]*\"", "", line)
            if re.search(r"(?i)vdd_scale", bare):
                e.append(f"第 {n} 行 VDD_SCALE 必須放在大括號內，例如 DC {{1.8*VDD_SCALE}}")
                break
        for m in re.finditer(r"(?im)^\s*let\s+(\w+)\s*=\s*[-+]?\d[\d.]*(?:e[-+]?\d+)?\s*$", src):
            if m.group(1) in metrics:
                e.append(
                    f"`let {m.group(1)} = 常數` 是硬寫答案；結果必須由量測（meas）或向量運算得到"
                    + MEAS_HINT.get(re.sub(r"_(ghz|mhz|khz|hz|db|dbm|mw|v|mv)$", "", m.group(1).lower()), "")
                )
        for n, line in enumerate(src.splitlines(), 1):
            m = re.match(r"(?i)\s*\.model\s+\S+\s+(\w+)", line)
            if m and m.group(1).lower() not in MODEL_TYPES:
                e.append(f"第 {n} 行 .model 的類型 `{m.group(1)}` 無效：BJT 要寫 NPN/PNP、MOS 寫 NMOS/PMOS、二極體寫 D")
                break
        d = dup_devices(src)
        if d:
            e.append("元件名稱重複：" + "、".join(d[:6]))
    elif fmt == "sv":
        if BAN_SV.search(src):
            e.append("含不允許的系統任務/include")
        if not re.search(r"parameter\s+SEED\b", src):
            e.append("tb 需有 `parameter SEED = 1;`")
        if LITERAL_RESULT.search(src) or LITERAL_SV.search(src):
            e.append("RESULT 輸出含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT, LITERAL_SV) + LIT_FIX)
    else:
        if BAN_PY.search(src):
            e.append("含不允許的 import/呼叫（os/sys/subprocess/open/eval/exec…）")
        if not re.match(r"\s*(#.*\n|\s*\n)*\s*SEED\s*=\s*\d+", src):
            e.append("檔案需以 `SEED = 1` 開頭")
        if LITERAL_RESULT.search(src):
            e.append("RESULT 含數字常數（硬寫答案）：" + literal_lines(src, LITERAL_RESULT) + LIT_FIX)
    return e


def _parse(out: str) -> dict:
    r = {m.group(1): float(m.group(2)) for m in RES.finditer(out)}
    for m in MEAS.finditer(out):
        r.setdefault(m.group(1), float(m.group(2)))
    return r


_NOISE_LINE = re.compile(
    r"^(Note: \w+: dc value used for op|Using SPARSE|Using KLU|\s*$|No. of Data Rows|Circuit:|Doing analysis at TEMP|Reference value|Trying gmin|Warning: singular matrix.*Trying|Gmin stepping|Source stepping|Note: Starting (dynamic|true) gmin|Warning: Dynamic gmin stepping failed|Note: True gmin stepping completed)"
)


def clean_log(log: str, keep: int = 4000) -> str:
    lines = [l for l in log.splitlines() if not _NOISE_LINE.match(l)]
    return "\n".join(lines)[-keep:]


def op_diagnose(files: dict, vmax_ratio: float = 8.0) -> str:
    main = next((k for k in files if k.endswith(".sp")), None)
    if not main:
        return ""
    t = re.sub(r"(?is)\.control.*?\.endc", "", files[main])
    if t.lstrip().startswith("."):
        t = "* diag\n" + t
    t = re.sub(r"(?im)^\.end\s*$", ".control\nop\nprint allv\nquit\n.endc\n.end", t)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "d.sp").write_text(t, encoding="utf-8")
        try:
            _, log = sh(["ngspice", "-b", "d.sp"], d, 40)
        except Exception:
            return ""
    v = {m.group(1): float(m.group(2)) for m in re.finditer(r"(?m)^([A-Za-z_][\w.#]*)\s*=\s*([-+.\deE]+)\s*$", log)}
    sup = max([abs(x) for k, x in v.items() if re.fullmatch(r"vdd\w*|vcc\w*|vin|supply", k, re.I)] + [1.0])
    bad = {k: x for k, x in v.items() if abs(x) > max(5.0, vmax_ratio * sup) and not k.endswith("#branch")}
    if not bad:
        return ""
    lst = ", ".join(f"{k}={x:.3g} V" for k, x in list(bad.items())[:4])
    return f"直流工作點診斷：{lst}（電源約 {sup:g} V），疑似回授極性接反或節點浮接。"


def run_scenarios(files: dict, fmt: str, timeout: int = 90) -> list[dict]:
    out = []
    for name, a, b in SCEN[fmt]:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for k, v in files.items():
                (d / k).write_text(v, encoding="utf-8")
            main = next(k for k in files if k.endswith(EXT[fmt]))
            if fmt == "sp":
                t = (d / main).read_text(encoding="utf-8")
                t = re.sub(r"(?im)^\s*\.param\s+VDD_SCALE\s*=\s*[-+]?[\d.]+\s*$", f".param VDD_SCALE={a}", t)
                t = re.sub(r"(?im)^\s*\.temp\s+[-+]?[\d.]+\s*$", f".temp {b}", t)
                if t.lstrip().startswith("."):
                    t = "* acceptance title\n" + t
                (d / main).write_text(t, encoding="utf-8")
                rc, log = sh(["ngspice", "-b", main], d, timeout)
                core = "\n".join(
                    l for l in log.splitlines()
                    if not re.match(r"\s*(Error: measure|Error: RHS|Error: &|Error: no such vector|Warning from checkvalid|Error: \S+: no such variable)", l)
                    and "failed!" not in l
                )
                got = _parse(log)
                fatal = re.search(
                    r"(?i)(fatal|error:|no such|unknown subckt|singular matrix" + ("" if got else "|timestep too small") + ")",
                    core,
                )
            elif fmt == "sv":
                srcs = [k for k in files if k.endswith(".sv")]
                rc, log = sh(["iverilog", "-g2012", "-Wall", f"-Ptb.SEED={a}", "-o", "s.vvp", *srcs], d, 60)
                fatal = rc != 0
                if rc == 0:
                    rc, log2 = sh(["vvp", "s.vvp"], d, timeout)
                    log += log2
            else:
                t = (d / main).read_text(encoding="utf-8")
                t = re.sub(r"(?m)^(\s*)SEED\s*=\s*\d+", rf"\g<1>SEED = {a}", t, count=1)
                (d / main).write_text(t, encoding="utf-8")
                rc, log = sh(["python3", "-I", main], d, timeout, env={"PYTHONHASHSEED": "0"})
                fatal = rc != 0
            res = _parse(log)
            mt = re.search(r"\$finish called at (\d+)", log)
            out.append({
                "scenario": name,
                "ok": rc == 0 and not fatal and bool(res),
                "results": res,
                "log": clean_log(log),
                "sim_time": int(mt.group(1)) if mt else None,
            })
    return out


def judge(specs: list[dict], runs: list[dict]) -> list[dict]:
    rows = []
    for s in specs:
        vals = [r["results"].get(s["name"]) if r["ok"] else None for r in runs]
        known = [v for v in vals if v is not None]
        op, t = s["op"], s["target"]
        if len(known) < len(vals) or not known:
            rows.append({**s, "per_scenario": vals, "worst": None, "status": "UNKNOWN"})
            continue
        if op == ">=":
            worst, ok = min(known), min(known) >= t
        elif op == "<=":
            worst, ok = max(known), max(known) <= t
        else:
            worst = max(known, key=lambda v: max(t[0] - v, v - t[1]))
            ok = all(t[0] <= v <= t[1] for v in known)
        rows.append({**s, "per_scenario": vals, "worst": worst, "status": "PASS" if ok else "FAIL"})
    return rows


PHYS = [
    (r"phase_margin|^pm_", lambda v: 0 < v < 180, "相位餘裕必須在 0~180° 之間"),
    (r"lock_time|settling_time|startup_time|t_lock", lambda v: v > 0, "時間類指標必須 > 0"),
    (r"spur.*dbc|dbc.*spur|phase_noise.*dbc", lambda v: v > -190, "dBc 類指標 ≤ -190 疑似下限夾值"),
    (r"jitter", lambda v: v > 0, "抖動必須 > 0"),
    (r"(^|_)(pct|percent)$|_percent$", lambda v: 0 <= v <= 100, "百分比必須在 0~100 之間"),
]


def implausible(rows: list[dict]) -> list[dict]:
    for r in rows:
        if r["status"] == "UNKNOWN":
            continue
        for pat, okf, why in PHYS:
            if re.search(pat, r["name"]):
                bad = [v for v in r["per_scenario"] if v is not None and not okf(v)]
                if bad:
                    r["status"] = "FAIL"
                    r["why"] = f"數值 {bad[0]} 物理上不合理：{why}。"
                break
    return rows


def src_hint(log: str, files: dict | None) -> str:
    if not files:
        return ""
    hits = re.findall(r"(\S+\.(?:sv|v)):(\d+):\s*([^\n]*)", log) + [
        (m[0], m[1], "") for m in re.findall(r'File "([^"]+\.py)", line (\d+)', log)
    ]
    out, seen = [], set()
    for fn, ln, msg in hits:
        key = (fn.split("/")[-1], int(ln))
        src = files.get(key[0])
        if key in seen or src is None:
            continue
        seen.add(key)
        lines = src.splitlines()
        if 1 <= key[1] <= len(lines):
            out.append(f"{key[0]} 第 {key[1]} 行：`{lines[key[1] - 1].strip()[:140]}`" + (f"（{msg.strip()[:80]}）" if msg.strip() else ""))
        if len(out) >= 4:
            break
    return "出錯的原始碼：" + "；".join(out) if out else ""


LANG_EXT = {
    "sp": ".sp", "spice": ".sp", "ngspice": ".sp", "cir": ".sp", "net": ".sp", "netlist": ".sp", "text": None, "": None,
    "sv": ".sv", "systemverilog": ".sv", "verilog": ".sv", "v": ".sv", "py": ".py", "python": ".py",
}


def extract_code(txt: str, fmt: str):
    want = EXT[fmt]
    files = {}
    for m in re.finditer(r"```([A-Za-z][\w+-]*)?(?:[ \t]+name=([\w.\-]+))?[ \t]*\n(.*?)(?:```|\Z)", txt, re.S):
        lang, name, body = (m.group(1) or "").lower(), m.group(2), m.group(3)
        closed = m.group(0).rstrip().endswith("```") and len(m.group(0)) > 3 + len(body) - 1 and m.group(0).endswith("```")
        ext = LANG_EXT.get(lang)
        if name and "." in name:
            ext = "." + name.rsplit(".", 1)[1].lower()
            ext = LANG_EXT.get(ext[1:], ext) if ext != want else want
        if ext is None and want == ".sp" and re.search(r"^\s*\.(end|tran|ac|dc|param|model)\b", body, re.M | re.I):
            ext = ".sp"
        if ext != want or not body.strip():
            continue
        files[name if name and name.endswith(want) else f"solution{want}"] = body
        if not closed:
            files["__truncated__"] = "1"
    diag = {"chars": len(txt), "head": txt.strip()[:160].replace("\n", " ⏎ "), "fences": txt.count("```")}
    if not files and fmt == "sp" and re.search(r"^\s*\.end\s*$", txt, re.M | re.I) and re.search(r"^\s*\.(tran|ac|dc)\b", txt, re.M | re.I):
        files[f"solution{want}"] = txt.strip() + "\n"
        diag["no_fence_raw"] = True
    trunc = files.pop("__truncated__", None)
    if trunc:
        diag["truncated"] = True
    if fmt == "sp" and files and not any(re.search(r"^\s*\.end\s*$", v, re.M | re.I) for v in files.values()):
        diag["truncated"] = True
    return files, diag


def _feedback(static: list[str], runs: list[dict], rows: list[dict], files: dict | None = None) -> str:
    if static:
        return "靜態檢查未過：" + "；".join(static)
    bad = [r for r in runs if not r["ok"]]
    if bad:
        return (
            "工具執行失敗/沒有 RESULT："
            + "；".join(f"{r['scenario']}: {ngspice_hint(r['log']) or r['log'][-500:]}" for r in bad[:2])
            + ("；" + src_hint(bad[0]["log"], files) if src_hint(bad[0]["log"], files) else "")
        )
    txt = "規格未達（取最差情境）：" + "；".join(
        f"{r['name']} 最差={r['worst']} 需 {r['op']} {r['target']}（各情境 {r['per_scenario']}）" + (f" ⚠{r['why']}" if r.get("why") else "")
        for r in rows if r["status"] != "PASS"
    )
    if files and any(k.endswith(".sp") for k in files):
        dg = op_diagnose(files)
        if dg:
            txt += "；⚠ " + dg
    if any(r["status"] == "UNKNOWN" for r in rows) and runs:
        h = ngspice_hint(runs[0]["log"])
        txt += "；有項目量不到（UNKNOWN）：" + (h or runs[0]["log"][-400:])
    return txt


def solve(llm, issue: dict, max_attempts: int = 3) -> dict:
    fmt = issue["solver_format"]
    tool = {"sp": "ngspice", "sv": "iverilog", "py": "python3"}[fmt]
    if not have(tool):
        raise SystemExit(f"缺少 {tool}")
    specs = [s for s in issue["specs"] if s["name"] in issue["acceptance"]["metrics"]]
    brief = (
        f"issue：{issue['title']}\n領域：{issue['domain']}｜solver_format={fmt}｜製程/模型假設：{issue['process_assumption']}\n情境：{issue['scenario']}\n"
        f"硬限制：{'；'.join(issue['constraints'])}\n取捨：{'；'.join(issue['tradeoffs']) if isinstance(issue['tradeoffs'], list) else issue['tradeoffs']}\n"
        f"常見陷阱（請避開）：{'；'.join(issue['pitfalls'])}\n測試台構想：{issue['acceptance']['testbench_sketch']}\n"
        "必須輸出的指標與規格：\n" + "\n".join(f"- {s['name']} {s['op']} {s['target']} {s.get('unit', '')}（{s.get('cond', '')}）" for s in specs)
    )
    base_brief = brief
    lib_txt, lib_ids = library.reference_text(issue)
    if lib_txt:
        brief += "\n\n" + lib_txt
    feedback, hist, best, best_score, prev = "", [], None, (-1, -1), {}
    last_sig = None
    last_bad: dict = {}
    for n in range(1, max_attempts + 1):
        try:
            if n == 2:
                small, _ = library.reference_text(issue, k=1, max_chars=3500)
                brief = base_brief + ("\n\n" + small if small else "")
            prev_txt = ""
            if prev:
                prev_txt = (
                    "\n\n# 目前最好的一版（請在這份基礎上修改；未達標指標對應的關鍵參數/結構必須實質改動）\n"
                    + "\n".join(
                        f"```{'spice' if k.endswith('.sp') else ('systemverilog' if k.endswith('.sv') else 'python')} name={k}\n{v}\n```"
                        for k, v in prev.items()
                    )
                )
            elif last_bad:
                prev_txt = (
                    "\n\n# 上一版（有靜態錯誤）：請只修正回饋列出的錯誤並重新輸出完整檔案\n"
                    + "\n".join(
                        f"```{'spice' if k.endswith('.sp') else ('systemverilog' if k.endswith('.sv') else 'python')} name={k}\n{v}\n```"
                        for k, v in last_bad.items()
                    )
                )
            fb_txt = f"\n\n# 上一輪驗收回饋（請修正後重新輸出完整檔案）\n{feedback}" if feedback else ""
            kw = {"compact": base_brief + prev_txt + fb_txt} if "compact" in inspect.signature(llm.complete).parameters else {}
            txt = llm.complete(system_for(fmt), brief + prev_txt + fb_txt, max_tokens=3200, tag=f"solve#{n}", **kw)
        except BudgetExceeded as e:
            hist.append({"attempt": n, "note": f"額度不足：{e}"})
            break
        files, diag = extract_code(txt, fmt)
        if (not files or diag.get("truncated")) and diag["fences"] == 0 and diag["chars"] < 1500 or (not files and getattr(llm, "last_finish", "") == "length"):
            try:
                txt2 = llm.complete(
                    system_for(fmt) + "\n\n【重要】不要輸出任何推理或說明文字；第一個字元就是 ``` 。",
                    brief + prev_txt + (f"\n\n# 上一輪驗收回饋\n{feedback}" if feedback else ""),
                    max_tokens=5000,
                    tag=f"solve#{n}b",
                )
                f2, d2 = extract_code(txt2, fmt)
                if f2:
                    files, diag, txt = f2, d2, txt2
                    diag["reask"] = True
            except BudgetExceeded:
                pass
        if not files:
            if diag["fences"] % 2 == 1:
                st = [f"回覆被截斷或程式碼區塊沒有收尾（共 {diag['chars']} 字元）：請精簡註解並以 ``` 收尾"]
            elif diag["chars"] < 40:
                st = [f"回覆幾乎是空的（{diag['chars']} 字元）"]
            else:
                st = [f"沒有可用的程式碼區塊：開頭為 {diag['head'][:80]}"]
        else:
            st = static_checks(files, fmt, issue["acceptance"]["metrics"])
            if diag.get("truncated") and not st:
                if fmt == "sp":
                    st = [f"程式碼疑似被截斷（沒有 .end 或最後區塊未收尾，共 {diag['chars']} 字元）：請縮短輸出並確保以 .end 結尾"]
                else:
                    st = [f"程式碼疑似被截斷（最後區塊未以 ``` 收尾，共 {diag['chars']} 字元）：請精簡註解與輸出長度"]
        if st and files:
            last_bad = files
        runs = [] if st else run_scenarios(files, fmt)
        if runs and fmt == "sv" and len(runs) > 1 and all(r.get("sim_time") == 0 for r in runs) and all(r["results"] == runs[0]["results"] for r in runs):
            st = ["模擬時間為 0 且三組 seed 結果完全相同：請用時脈驅動的行為模型與隨機激勵"]
            runs = []
        rows = implausible(judge(specs, runs)) if runs else [{**s, "per_scenario": [], "worst": None, "status": "UNKNOWN"} for s in specs]
        ok = not st and all(r["status"] == "PASS" for r in rows)
        gold = None
        if ok and fmt == "sv":
            gold = golden.check(files, text=base_brief)
            if gold["applicable"] and not gold["ok"]:
                ok = False
        cur = {"files": files, "static": st, "runs": runs, "rows": rows, "ok": ok, "attempt": n, "golden": gold}
        score = (sum(r["status"] == "PASS" for r in rows) if runs and not st else 0, n)
        if best is None or score >= best_score:
            best, best_score, prev = cur, score, (files if runs and not st else prev)
        hist.append({
            "attempt": n,
            "llm": (f"{getattr(llm, 'last_provider', '')}/{getattr(llm, 'last_model', '')}" if getattr(llm, "last_provider", "") else ""),
            "static": st,
            "raw": {k: diag[k] for k in ("chars", "fences", "head")} | ({"reask": True} if diag.get("reask") else {}) | {"finish": getattr(llm, "last_finish", "")},
            "specs": [{"name": r["name"], "worst": r["worst"], "status": r["status"]} for r in rows],
        })
        if ok:
            break
        feedback = _feedback(st, runs, rows, files)
        sig = tuple(r["worst"] for r in rows) if runs and not st else None
        if sig is not None and sig == last_sig:
            failed_names = [r["name"] for r in rows if r["status"] != "PASS"]
            feedback = (
                f"⚠ 這一輪的所有指標數值與上一輪完全相同（未達標：{', '.join(failed_names) or '無'}）。"
                "請實質修改決定這些指標的架構或參數，禁止原樣輸出。\n"
            ) + feedback
        last_sig = sig if sig is not None else last_sig
        if gold and gold["applicable"] and not gold["ok"]:
            feedback += "\n\n獨立驗收未通過：" + "；".join(gold["errors"][:6])
    return {
        "issue_id": issue["id"],
        "title": issue["title"],
        "format": fmt,
        "tool": tool,
        "attempts": len(hist),
        "history": hist,
        "library": lib_ids,
        "passed": bool(best and best["ok"]),
        "best": best,
        "golden": (best or {}).get("golden"),
        "scenarios": [s[0] for s in SCEN[fmt]],
    }


def save(res: dict, issue: dict) -> Path:
    d = SOLUTIONS / issue["id"]
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    b = res["best"] or {"files": {}, "rows": [], "runs": [], "static": ["無輸出"]}
    for k, v in b["files"].items():
        (d / k).write_text(v, encoding="utf-8")
    figs = []
    sp = next((v for k, v in b["files"].items() if k.endswith(".sp")), None)
    if sp:
        from . import viz
        figs = viz.write_all(d, sp, issue["title"])
    L = [
        f"# 驗收報告 — {issue['id']}｜{issue['title']}",
        "",
        f"- 結論：{'✅ **全部 spec 在最差情境下 PASS**' if res['passed'] else '❌ **未通過驗收**'}（{res['attempts']} 輪；工具 `{res['tool']}`；情境 {', '.join(res['scenarios'])}）",
        "- 判定方式：程式依工具輸出，取各情境**最差值**比對 spec；LLM 的文字宣稱不算",
        "",
        "| Spec | 條件 | 目標 | 最差值 | 各情境 | 判定 |",
        "|---|---|---|---|---|---|",
    ]
    for r in b["rows"]:
        L.append(
            f"| `{r['name']}` | {r['op']} | {r['target']} {r.get('unit', '')} | {r['worst'] if r['worst'] is not None else '—'} | "
            f"{r['per_scenario']} | {'✅' if r['status'] == 'PASS' else ('❌' if r['status'] == 'FAIL' else '❔')} {r['status']}{' ⚠數值不合理' if r.get('why') else ''} |"
        )
    py_src = "\n".join(v for k, v in b["files"].items() if k.endswith(".py"))
    cr = const_results(py_src) if py_src else []
    if cr:
        L += ["", f"- ⚠ 下列 RESULT 變數只被指定過常數：{', '.join(f'`{x}`' for x in cr)}。"]
    if res.get("library"):
        L += ["", f"- 參考範例庫：{', '.join(res['library'])}"]
    if figs:
        L += ["", "## 電路與響應圖", *[f"- `{x}`" for x in figs]]
    g = b.get("golden")
    if g is not None:
        L += ["", "## 獨立驗收（harness 的 golden testbench）"]
        if not g["applicable"]:
            L += [f"- 未套用：{g['why']}"]
        else:
            L += [f"- 結論：{'✅ 通過' if g['ok'] else '❌ 未通過'}｜DUT `{g['info']['module']}`"]
            L += [f"  - {x}" for x in g.get("errors", [])]
    L += ["", "## 嘗試紀錄"]
    for h in res["history"]:
        L.append(
            f"- 第 {h['attempt']} 輪"
            + (f"（LLM：{h['llm']}）" if h.get("llm") else "")
            + "："
            + (("靜態檢查未過：" + "；".join(h["static"])) if h.get("static") else (h.get("note") or "；".join(f"{s['name']}={s['worst']}({s['status']})" for s in h["specs"])))
        )
    if b["static"]:
        L += ["", "## 最後一輪的靜態檢查問題", *[f"- {x}" for x in b["static"]]]
    L += ["", "## 檔案", *[f"- `{k}`" for k in b["files"]], "", "## 各情境工具輸出（末段）"]
    for r in b["runs"]:
        L += [f"### {r['scenario']}（{'ok' if r['ok'] else '失敗'}）", "```", r["log"][-800:], "```"]
    L += ["", "> 開源工具、內嵌理想/level-1 模型；結果只代表此模型，不代表任何實際製程。"]
    (d / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    wjson(
        d / "result.json",
        {k: res[k] for k in ("issue_id", "title", "format", "tool", "attempts", "history", "passed", "scenarios")}
        | {"specs": [{k: r[k] for k in ("name", "op", "target", "worst", "per_scenario", "status")} for r in b["rows"]]},
    )
    return d


def selftest_issue(fmt: str, date: dt.date) -> dict:
    sp = {
        "sp": [("f3db_hz", "between", [900, 1100], "Hz"), ("dc_gain_db", ">=", -0.5, "dB"), ("vout_ratio", "between", [0.99, 1.01], "ratio"), ("settle_dummy_x", "<=", 1000, "x")],
        "sv": [("max_err_lsb", "<=", 0.51, "LSB"), ("codes_tested", ">=", 1000, "count"), ("monotonic_violations", "<=", 0, "count"), ("neg_codes", "<=", 0, "count")],
        "py": [("sndr_db", "between", [46, 53], "dB"), ("enob_bits", "between", [7.4, 8.6], "bit"), ("samples", ">=", 1000, "count"), ("clip_count", "<=", 0, "count")],
    }[fmt]
    return {
        "id": f"ISS-{date:%Y%m%d}-SELFTEST-{fmt}",
        "title": f"pipeline self-test ({fmt})",
        "domain": {"sp": "analog", "sv": "digital", "py": "mixed"}[fmt],
        "theme": "selftest",
        "scenario": "管線自我測試（非真實難題）",
        "difficulty": 1,
        "process_assumption": "理想元件",
        "solver_format": fmt,
        "specs": [{"name": n, "op": o, "target": t, "unit": u, "cond": "selftest"} for n, o, t, u in sp],
        "constraints": ["無"],
        "tradeoffs": ["無"],
        "pitfalls": ["硬寫答案", "忽略 corner"],
        "corners": ["TT", "SS_hot", "FF_cold"],
        "deliverables": ["解答檔"],
        "date": date.isoformat(),
        "acceptance": {"tool": {"sp": "ngspice", "sv": "iverilog", "py": "python"}[fmt], "testbench_sketch": "selftest", "metrics": [x[0] for x in sp]},
    }
```[cite: 1]
