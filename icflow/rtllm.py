"""RTLLM（MIT 授權，github.com/hkust-zhiyao/RTLLM v2.x，50 題）評測：用 iverilog 當模擬器，量測本 agent 的 LLM 寫 RTL 的真實通過率。

用途：這是 *外部、第三方* 的題目與 testbench（不是我們自己寫的），拿來當「agent 能力」的獨立指標，
並可回頭檢視哪一類題型（算術/記憶體/控制/雜項）會失敗，決定下一步該補哪個 golden 或範例。
不把 RTLLM 檔案放進本 repo（只在執行時 clone/讀取），避免授權與體積問題。
"""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from .common import fence_files, have, sh
from .ledger import BudgetExceeded

PASS_RE = re.compile(r"Your Design Passed")
SYS = ("你是資深 Verilog 工程師。只輸出一個 ```verilog 區塊（完整、可用 iverilog -g2012 編譯的 Verilog-2001 風格程式，含所有需要的子模組），"
       "module 名稱、埠名、位寬、參數與 reset 極性必須與題目完全一致；不要輸出 testbench；不要其他說明文字。")


def discover(root: Path) -> list[dict]:
    out = []
    for desc in sorted(root.rglob("design_description.txt")):
        d = desc.parent
        tb = d / "testbench.v"
        ver = next(iter(sorted(d.glob("verified_*.v"))), None)
        if not tb.exists() or ver is None:
            continue
        text = desc.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"Module name:\s*\n?\s*(\w+)", text)
        name = m.group(1) if m else d.name
        rel = d.relative_to(root).parts
        out.append({"name": d.name, "module": name, "dir": d, "category": rel[0] if len(rel) > 1 else "", "desc": text, "tb": tb, "verified": ver})
    return out


def run_tb(design: dict, code: str, timeout: int = 60) -> dict:
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "dut.v").write_text(code, encoding="utf-8")
        shutil.copy(design["tb"], t / "testbench.v")
        rc, log = sh(["iverilog", "-g2012", "-o", "s.vvp", "testbench.v", "dut.v"], t, 60)
        if rc != 0:
            return {"syntax": False, "func": False, "log": log[-600:]}
        rc, out = sh(["vvp", "s.vvp"], t, timeout)
        return {"syntax": True, "func": bool(PASS_RE.search(out)) and "Failed" not in out, "log": out[-600:]}


def _last(log: str, key: str = "") -> str:
    ls = [l.strip() for l in (log or "").splitlines() if l.strip()]
    hit = [l for l in ls if key and key in l.lower()]
    return ((hit or ls or [""])[0])[:110]


def sanity(designs: list[dict]) -> list[dict]:
    """確認每題的『參考解 + testbench』在 iverilog 下真的會過；不會過的題目（tb 只支援商用模擬器等）從評測中排除。"""
    res = []
    for d in designs:
        code = d["verified"].read_text(encoding="utf-8", errors="replace")
        code = re.sub(rf"\bmodule\s+verified_{re.escape(d['module'])}\b", f"module {d['module']}", code)
        if not re.search(rf"\bmodule\s+{re.escape(d['module'])}\b", code):      # 題庫裡參考解的模組名與 tb 實例化的名稱不一致時，把第一個 verified_* 模組改成 tb 要的名稱
            code = re.sub(r"\bmodule\s+verified_\w+", f"module {d['module']}", code, count=1)
        code = re.sub(r"\bverified_(\w+)", lambda m: m.group(1) if m.group(1) == d["module"] else m.group(0), code)
        r = run_tb(d, code)
        res.append({"name": d["name"], "ok": r["func"], "why": "" if r["func"] else (("編譯失敗：" + _last(r["log"], "error")) if not r["syntax"] else "tb 未輸出 Passed")})
    return res


def solve_one(llm, d: dict, attempts: int = 2) -> dict:
    feedback, hist = "", []
    for n in range(1, attempts + 1):
        try:
            txt = llm.complete(SYS, d["desc"] + (f"\n\n上一輪未通過，輸出如下，請修正後重新輸出完整程式：\n{feedback}" if feedback else ""), max_tokens=3000, tag=f"rtllm:{d['name']}#{n}")
        except BudgetExceeded as e:
            hist.append({"attempt": n, "note": f"額度不足：{e}"})
            return {"name": d["name"], "syntax": False, "func": False, "attempts": n, "hist": hist, "budget": True}
        code = "\n".join(fence_files(txt).values()) or txt
        r = run_tb(d, code)
        hist.append({"attempt": n, "syntax": r["syntax"], "func": r["func"], "why": "" if r["func"] else _last(r["log"], "error")})
        if r["func"]:
            return {"name": d["name"], "syntax": True, "func": True, "attempts": n, "hist": hist}
        feedback = r["log"]
    return {"name": d["name"], "syntax": hist[-1]["syntax"], "func": False, "attempts": attempts, "hist": hist}


def spread(items: list[dict], n: int) -> list[dict]:
    """限制題數時輪流從各類別各取一題（避免 limit=5 全落在同一個最簡單的類別）。"""
    keys = list(dict.fromkeys(i.get("category", "") for i in items))
    buckets = {k: [i for i in items if i.get("category", "") == k] for k in keys}
    out = []
    while len(out) < n and any(buckets.values()):
        for k in keys:
            if buckets[k] and len(out) < n:
                out.append(buckets[k].pop(0))
    return out


def evaluate(llm, root: Path, only: list[str] | None = None, limit: int | None = None, attempts: int = 2) -> dict:
    if not have("iverilog"):
        raise SystemExit("缺 iverilog")
    ds = discover(root)
    if not ds:
        raise SystemExit(f"在 {root} 找不到 RTLLM 題目（需要 design_description.txt + testbench.v + verified_*.v）")
    san = {s["name"]: s for s in sanity(ds)}
    usable = [d for d in ds if san[d["name"]]["ok"]]
    if only:
        usable = [d for d in usable if d["name"] in only or d["category"] in only]
    if limit:
        usable = spread(usable, limit)
    rows = []
    for d in usable:
        r = solve_one(llm, d, attempts)
        r["category"] = d["category"]
        rows.append(r)
        if r.get("budget"):
            break
    return {"total": len(ds), "excluded": [s for s in san.values() if not s["ok"]], "rows": rows, "attempts": attempts}


def report(res: dict) -> str:
    rows = res["rows"]
    n = len(rows)
    syn = sum(r["syntax"] for r in rows)
    fn1 = sum(1 for r in rows if r["func"] and r["attempts"] == 1)
    fn = sum(r["func"] for r in rows)
    L = ["# RTLLM 評測報告（第三方題目 + testbench，iverilog）", "",
         f"- 題庫共 {res['total']} 題；參考解在 iverilog 下無法通過而排除 {len(res['excluded'])} 題；本次評測 {n} 題（每題最多 {res['attempts']} 輪，第二輪會看到第一輪的模擬輸出）",
         f"- 語法可編譯：{syn}/{n}｜功能通過（第 1 輪）：{fn1}/{n}｜功能通過（含修正輪）：{fn}/{n}（{(100.0 * fn / n if n else 0):.1f}%）",
         "- 判定：只看題庫自帶 testbench 是否印出 `Your Design Passed`（程式判定，不看 LLM 宣稱）；題庫的 testbench 本身偏小，**通過不等於設計完全正確**", ""]
    cats = {}
    for r in rows:
        cats.setdefault(r["category"] or "—", []).append(r)
    L += ["## 依類別", "| 類別 | 題數 | 通過 | 通過率 |", "|---|---|---|---|"]
    for c, rs in sorted(cats.items()):
        p = sum(x["func"] for x in rs)
        L.append(f"| {c} | {len(rs)} | {p} | {100.0 * p / len(rs):.0f}% |")
    L += ["", "## 逐題", "| 題目 | 類別 | 語法 | 功能 | 輪數 |", "|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['name']} | {r['category']} | {'✅' if r['syntax'] else '❌'} | {'✅' if r['func'] else '❌'} | {r['attempts']} |")
    fails = [r for r in rows if not r["func"] and r.get("hist") and r["hist"][-1].get("why")]
    if fails:
        L += ["", "## 失敗題目的最後一輪錯誤（第一行）", *[f"- {r['name']}：`{r['hist'][-1]['why']}`" for r in fails]]
    if res["excluded"]:
        L += ["", "## 排除的題目（參考解在 iverilog 下不過）", *[f"- {e['name']}：{e['why']}" for e in res["excluded"]]]
    L += ["", "> 來源：RTLLM（Lu et al., ASP-DAC 2024，MIT 授權）。本報告是 agent 寫 RTL 能力的外部指標，與 challenge/tapeout 流程無關。"]
    return "\n".join(L) + "\n"
