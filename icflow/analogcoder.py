"""AnalogCoder（MIT 授權，github.com/laiyao1/AnalogCoder，24 題類比電路）評測。

只在執行時 clone 題庫（不放進本 repo）。範圍：Id 1~15（Amplifier / Inverter / CurrentMirror / Opamp，
不需子電路庫）；Id 16~24（振盪器、積分器、PLL…）需要它的 subcircuit 庫與 scipy 後處理，本評測不含。
判定：把模型生成的 PySpice 程式與題庫自帶的 problem_check 腳本串起來在 ngspice 上執行，exit code 0 才算通過
（與原 gpt_run.py 的 check_function 相同的組裝方式）；程式判定，不看 LLM 宣稱。
與原論文的差異（誠實標示）：原版另有 MOSFET 偏壓區域檢查的回饋與多次取樣 pass@k；本版只做「題庫 check 腳本通過與否」，
每題最多 N 輪（失敗輸出回饋給模型），數字不可與論文直接比較。
"""
from __future__ import annotations

import ast
import csv
import re
import tempfile
from pathlib import Path

from .common import have, sh
from .ledger import BudgetExceeded

SIMPLE_TYPES = ("Amplifier", "Opamp", "Inverter", "CurrentMirror")
ALLOWED_IMPORTS = {"PySpice", "numpy", "math"}
BAN_CALLS = {"open", "eval", "exec", "compile", "__import__", "input", "globals", "getattr", "setattr", "breakpoint"}


def _spice_env() -> dict:
    """PySpice 找 libngspice 用的環境變數（sh 會清掉環境）；apt 的 libngspice0 只有 .so.0，沒有開發用的 .so 連結。"""
    import glob
    import os
    v = os.environ.get("NGSPICE_LIBRARY_PATH")
    if not v:
        c = sorted(glob.glob("/usr/lib/*/libngspice.so*") + glob.glob("/usr/lib/libngspice.so*") + glob.glob("/usr/local/lib/libngspice.so*"))
        v = c[0] if c else ""
    return {"NGSPICE_LIBRARY_PATH": v} if v else {}


def discover(root: Path) -> list[dict]:
    out = []
    with open(root / "problem_set.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["Type"] not in SIMPLE_TYPES:
                continue
            out.append({"id": int(r["Id"]), "level": r["Level"], "task": r["Circuit"].strip(), "input": r["Input"].strip(),
                        "output": r["Output"].strip(), "type": r["Type"], "root": root})
    return out


def build_prompt(d: dict) -> str:
    t = (d["root"] / "prompt_template.md").read_text(encoding="utf-8")
    return t.replace("[TASK]", d["task"]).replace("[INPUT]", d["input"]).replace("[OUTPUT]", d["output"])


def extract(text: str) -> str:
    """與原版相同：取第一個 code fence，補上 PySpice import，截到 `circuit.simulator()` 那行為止。"""
    m = re.search(r"```[^\n]*\n(.*?)```", text, re.S)
    code = m.group(1) if m else ""
    code = "\n".join(l for l in code.split("\n") if l.strip())
    if not code:
        return ""
    if "from PySpice.Spice.Netlist import Circuit" not in code:
        code = "from PySpice.Spice.Netlist import Circuit\n" + code
    if "from PySpice.Unit import *" not in code:
        code = "from PySpice.Unit import *\n" + code
    out = ""
    for line in code.split("\n"):
        out += line + "\n"
        if "circuit.simulator()" in line:
            break
    if "simulator = circuit.simulator()" not in out:
        out += "simulator = circuit.simulator()\n"
    return out


def unsafe(code: str) -> str:
    """生成的程式會被執行：只允許 PySpice/numpy/math，禁止檔案/系統/動態執行。回傳違規說明，空字串＝通過。"""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"語法錯誤：第 {e.lineno} 行 {e.msg}"
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    return f"不允許 import {a.name}"
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                return f"不允許 from {n.module} import"
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in BAN_CALLS:
            return f"不允許呼叫 {n.func.id}()"
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__"):
            return f"不允許存取 {n.attr}"
    return ""


SHIM = (Path(__file__).parent / "_pyspice_shim.py").read_text(encoding="utf-8")


def assemble(d: dict, code: str) -> str:
    """與原 check_function 相同：Amplifier/Opamp 會把 Vin 來源改成 `dc <V> ac 1u`；其餘直接串接檢查腳本。"""
    test = (d["root"] / "problem_check" / f"{d['type']}.py").read_text(encoding="utf-8")
    if d["type"] in ("Amplifier", "Opamp"):
        lines = []
        for line in code.splitlines(True):
            if line.startswith("circuit.V") and "vin" in line.lower():
                parts = line.split("#")[0].strip().rstrip(")").split(",")
                raw = parts[-1].strip()
                if raw and raw[0] in "\"'":
                    raw = raw[1:-1]
                volt = raw.split(" ")[1] if "dc" in raw.lower() and len(raw.split(" ")) > 1 else raw
                parts[-1] = f' "dc {volt} ac 1u"'
                line = ",".join(parts) + ")\n"
            lines.append(line)
        code = "".join(lines)
    return SHIM + "\n" + code + "\n" + test


def run_check(d: dict, code: str, timeout: int = 90) -> dict:
    if not code.strip():
        return {"ok": False, "stage": "extract", "log": "沒有找到 ```python 程式區塊"}
    bad = unsafe(code)
    if bad:
        return {"ok": False, "stage": "static", "log": bad}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "check.py").write_text(assemble(d, code), encoding="utf-8")
        rc, out = sh(["python3", "-I", "-u", "check.py"], t, timeout, env=_spice_env())
    ok = rc == 0 and "does not function correctly" not in out
    stage = "pass" if ok else ("function" if "does not function" in out or "Please fix" in out else "execute")
    return {"ok": ok, "stage": stage, "log": out[-700:]}


def _why(log: str) -> str:
    """失敗原因：略過 ngspice 的良性訊息（Using SPARSE…、Warning），取最後一行有意義的輸出。"""
    ls = [l.strip() for l in log.splitlines() if l.strip() and not l.strip().startswith(("Using SPARSE", "Warning", "Note", "Circuit:", "Doing analysis"))]
    return (ls[-1] if ls else "(check 腳本沒有輸出訊息)")[:140]


def sanity(ds: list[dict]) -> list[dict]:
    """題庫自帶的 sample_design 參考解 + check 腳本能否在本機通過；不能通過的題目（環境缺 ngspice 共享庫等）會被排除。"""
    res = []
    for d in ds:
        p = d["root"] / "sample_design" / f"p{d['id']}.py"
        if not p.exists():
            res.append({"id": d["id"], "ok": False, "why": "無參考解"})
            continue
        code = extract("```python\n" + p.read_text(encoding="utf-8", errors="replace") + "\n```")
        r = run_check(d, code)
        res.append({"id": d["id"], "ok": r["ok"], "why": "" if r["ok"] else r["stage"] + "：" + ([l for l in r["log"].splitlines() if l.strip()] or [""])[-1][:100]})
    return res


def solve_one(llm, d: dict, attempts: int = 2) -> dict:
    prompt, fb, hist = build_prompt(d), "", []
    sys_p = "你是資深類比 IC 設計工程師。依題目指示輸出設計說明與一個 ```python 程式區塊（PySpice，只用 PySpice/numpy/math，不得讀寫檔案）。"
    for n in range(1, attempts + 1):
        try:
            txt = llm.complete(sys_p, prompt + (f"\n\n上一輪的程式未通過驗收，輸出如下，請修正後重新輸出完整程式：\n{fb}" if fb else ""),
                               max_tokens=3000, tag=f"analogcoder:p{d['id']}#{n}")
        except BudgetExceeded as e:
            hist.append({"attempt": n, "note": f"額度不足：{e}"})
            return {"id": d["id"], "ok": False, "attempts": n, "hist": hist, "budget": True}
        r = run_check(d, extract(txt))
        hist.append({"attempt": n, "stage": r["stage"], "why": _why(r["log"])})
        if r["ok"]:
            return {"id": d["id"], "ok": True, "attempts": n, "hist": hist}
        fb = r["log"]
    return {"id": d["id"], "ok": False, "attempts": attempts, "hist": hist}


def evaluate(llm, root: Path, only: list[int] | None = None, limit: int | None = None, attempts: int = 2) -> dict:
    if not have("python3"):
        raise SystemExit("缺 python3")
    try:
        import PySpice  # noqa: F401
    except Exception:
        raise SystemExit("缺 PySpice（pip install PySpice；並需 libngspice：apt install libngspice0）")
    ds = discover(root)
    if not ds:
        raise SystemExit(f"在 {root} 找不到 AnalogCoder 題庫（需要 problem_set.tsv 與 problem_check/）")
    san = {s["id"]: s for s in sanity(ds)}
    usable = [d for d in ds if san[d["id"]]["ok"]]
    if only:
        usable = [d for d in usable if d["id"] in only]
    if limit:
        usable = usable[:limit]
    rows = []
    for d in usable:
        r = solve_one(llm, d, attempts)
        r.update(level=d["level"], type=d["type"], task=d["task"])
        rows.append(r)
        if r.get("budget"):
            break
    return {"total": len(ds), "excluded": [s for s in san.values() if not s["ok"]], "rows": rows, "attempts": attempts}


def report(res: dict) -> str:
    rows = res["rows"]
    n = len(rows)
    p1 = sum(1 for r in rows if r["ok"] and r["attempts"] == 1)
    p = sum(r["ok"] for r in rows)
    L = ["# AnalogCoder 評測報告（第三方題庫 + check 腳本，PySpice/ngspice）", "",
         f"- 範圍：題庫 24 題中不需子電路庫的 Amplifier/Opamp/Inverter/CurrentMirror 共 {res['total']} 題（Id 1~15）；參考解在本機無法通過而排除 {len(res['excluded'])} 題；本次評測 {n} 題（每題最多 {res['attempts']} 輪）",
         f"- 通過（第 1 輪）：{p1}/{n}｜通過（含修正輪）：{p}/{n}（{(100.0 * p / n if n else 0):.1f}%）",
         "- 判定：題庫自帶 check 腳本 exit code 為 0（程式判定）。**與論文數字不可直接比較**：本版無 MOSFET 偏壓區域回饋、無 pass@k 多次取樣；題庫的 check 只驗最基本功能（有電流/增益/反相/定電流），**通過不等於設計達到規格**", ""]
    L += ["## 逐題", "| Id | 難度 | 類型 | 題目 | 結果 | 輪數 |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['level']} | {r['type']} | {r['task'][:60]} | {'✅' if r['ok'] else '❌'} | {r['attempts']} |")
    lv = {}
    for r in rows:
        lv.setdefault(r["level"], []).append(r["ok"])
    L += ["", "## 依難度", "| 難度 | 題數 | 通過 |", "|---|---|---|", *[f"| {k} | {len(v)} | {sum(v)} |" for k, v in lv.items()]]
    fails = [r for r in rows if not r["ok"] and r.get("hist") and r["hist"][-1].get("why")]
    if fails:
        L += ["", "## 失敗題目的最後一輪錯誤", *[f"- p{r['id']}（{r['hist'][-1]['stage']}）：`{r['hist'][-1]['why']}`" for r in fails]]
    if res["excluded"]:
        L += ["", "## 排除的題目（參考解不過）", *[f"- p{e['id']}：{e['why']}" for e in res["excluded"]]]
    L += ["", "> 來源：AnalogCoder（Lai et al., AAAI 2025，MIT 授權）。本報告是 agent 寫類比電路拓樸的外部指標，與 challenge/tapeout 流程無關。"]
    return "\n".join(L) + "\n"
