from __future__ import annotations

import argparse
from pathlib import Path
import datetime as dt
import os
import sys

from . import day1, day2, issue_agent, mailer, solver_agent
from .common import STATE, cfg, rw_json, wjson
from .ledger import BudgetExceeded, Ledger
from .llm import get_llm


def ROOT_ISSUES():
    from .common import ROOT
    return ROOT / "issues"


def today() -> dt.date:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()


def run_day(n: int, mock: bool, date: dt.date) -> None:
    c = cfg()
    ledger = Ledger(f"day{n}", c["budget"][f"day{n}_tokens"])
    prog = rw_json(STATE / "progress.json", {}) or {}
    if n == 1:
        stages = day1.run(get_llm(mock, ledger), mock, date)
    else:
        stages = day2.run(mock)
    prog[f"day{n}"] = date.isoformat()
    wjson(STATE / "progress.json", prog)
    for s in stages:
        print(f"[{s.status:7}] #{s.num} {s.title} — {s.summary}")


def _load_issue_for_rerun(key: str):
    """依編號找 issues/<id>.json；可只寫尾碼（013）但必須唯一。回傳 (issue, 原 .md 路徑)；id 改成 <id>-rN 以免覆蓋舊結果。"""
    import json as _json
    d = ROOT_ISSUES()
    ids = sorted(p.stem for p in Path(d).glob("ISS-*.json") if not p.name.endswith(".topic.json"))
    key = key.strip()
    hit = [i for i in ids if i == key] or [i for i in ids if i.endswith("-" + key) or i.endswith(key)]
    if not hit:
        sys.exit(f"找不到題目 {key}。現有：{', '.join(ids[-15:]) or '（issues/ 是空的）'}")
    if len(hit) > 1:
        sys.exit(f"{key} 對到多題，請寫完整編號：{', '.join(hit)}")
    base = hit[0]
    issue = _json.loads((Path(d) / f"{base}.json").read_text(encoding="utf-8"))
    n = 1 + len(list((Path(d).parent / "solutions").glob(f"{base}-r*")))
    issue["id"] = f"{base}-r{n}"
    return issue, Path(d) / f"{base}.md"


def _json_dumps(o):
    import json
    return json.dumps(o, ensure_ascii=False, indent=1, default=str)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="icflow")
    ap.add_argument("cmd", choices=["day1", "day2", "auto", "mail", "issue", "solve", "challenge", "rtllm", "analogcoder"])
    ap.add_argument("--mode", choices=["auto", "user"], default="auto", help="issue 指令：auto=agent 自主出題；user=使用者提供規格")
    ap.add_argument("--domain", choices=issue_agent.DOMAINS)
    ap.add_argument("--issue-json", help="solve 指令：issue 的 .json 路徑")
    ap.add_argument("--issue-id", help="challenge 指令：重解已存在的題目（如 ISS-20261220-013，或只寫 013；結果存成 <id>-rN，不覆蓋舊結果）")
    ap.add_argument("--solution-dir", help="mail 指令：寄出驗收結果資料夾")
    ap.add_argument("--selftest", choices=["sp", "sv", "py"], help="challenge --mock：用管線自我測試題（解答真的會被工具驗收）")
    ap.add_argument("--issue-file", help="mail 指令：寄出指定的 issue .md（含 .json 附件）")
    ap.add_argument("--rtllm-dir", help="rtllm 指令：RTLLM repo 的本機路徑（git clone https://github.com/hkust-zhiyao/RTLLM）")
    ap.add_argument("--analogcoder-dir", help="analogcoder 指令：AnalogCoder repo 的本機路徑（git clone https://github.com/laiyao1/AnalogCoder）")
    ap.add_argument("--only", help="rtllm 指令：只跑這些題目或類別，逗號分隔（如 counter_12,Memory）；analogcoder 指令：題號，如 1,2,5")
    ap.add_argument("--limit", type=int, help="rtllm 指令：最多跑幾題")
    ap.add_argument("--attempts", type=int, default=2, help="rtllm 指令：每題最多幾輪（預設 2）")
    ap.add_argument("--spec-file")
    ap.add_argument("--spec-text", default="")
    ap.add_argument("--min-difficulty", type=int)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--date")
    ap.add_argument("--day", type=int, choices=[1, 2])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--plan", action="store_true", help="只決定今天要跑哪一天（輸出 day=N），不執行")
    a = ap.parse_args(argv)
    date = dt.date.fromisoformat(a.date) if a.date else today()
    if a.cmd == "issue":
        c = cfg()
        text = Path(a.spec_file).read_text(encoding="utf-8") if a.spec_file else a.spec_text
        if a.mode == "user" and not text.strip():
            sys.exit("user 模式需要 --spec-file 或 --spec-text")
        ledger = Ledger("issue", c["budget"]["issue_tokens"])
        i = issue_agent.generate(get_llm(a.mock, ledger), a.mode, a.domain, text, a.min_difficulty or c["issue"]["min_difficulty"], date)
        md = issue_agent.save(i)
        print(f"{i['id']} [{i['domain']}] {i['title']} difficulty={i['difficulty']} validated={i['validated']}\nfile={md}")
        for w in i["warnings"]:
            print("WARN:", w)
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write(f"issue_file={md}\nissue_title={i['id']} {i['title']}\nissue_domain={i['domain']}\n")
        return
    if a.cmd == "analogcoder":
        from . import analogcoder as ac
        if not a.analogcoder_dir:
            sys.exit("analogcoder 需要 --analogcoder-dir")
        root = Path(a.analogcoder_dir)
        outd = Path(ROOT_ISSUES()).parent / "evals" / "analogcoder"
        outd.mkdir(parents=True, exist_ok=True)
        if a.mock:        # 只驗證題庫在本機 PySpice/ngspice 下可用，不呼叫 LLM
            ds = ac.discover(root)
            san = ac.sanity(ds)
            print(f"AnalogCoder 題庫（不需子電路庫）{len(ds)} 題；參考解可通過 {sum(x['ok'] for x in san)} 題；排除：" + ", ".join(f"p{x['id']}({x['why'][:60]})" for x in san if not x["ok"]))
            return
        only = [int(x) for x in (a.only or "").split(",") if x.strip().isdigit()] or None
        res = ac.evaluate(get_llm(False, Ledger("analogcoder", int(os.environ.get("IC_ANALOGCODER_TOKENS") or "300000"))), root, only, a.limit, a.attempts)
        (outd / "report.md").write_text(ac.report(res), encoding="utf-8")
        (outd / "results.json").write_text(_json_dumps(res), encoding="utf-8")
        rows = res["rows"]
        print(f"AnalogCoder：{sum(r['ok'] for r in rows)}/{len(rows)} 題通過 → {outd / 'report.md'}")
        return
    if a.cmd == "rtllm":
        from . import rtllm
        if not a.rtllm_dir:
            sys.exit("rtllm 需要 --rtllm-dir")
        root = Path(a.rtllm_dir)
        outd = Path(ROOT_ISSUES()).parent / "evals" / "rtllm"
        outd.mkdir(parents=True, exist_ok=True)
        if a.mock:        # 只驗證題庫在本機模擬器下可用，不呼叫 LLM
            ds = rtllm.discover(root)
            san = rtllm.sanity(ds)
            ok = [x["name"] for x in san if x["ok"]]
            print(f"RTLLM 題庫 {len(ds)} 題；參考解在 iverilog 下可通過 {len(ok)} 題；排除：" + ", ".join(f"{x['name']}({x['why']})" for x in san if not x["ok"]))
            return
        res = rtllm.evaluate(get_llm(False, Ledger("rtllm", int(os.environ.get("IC_RTLLM_TOKENS") or "600000"))), root,
                             [x for x in (a.only or "").split(",") if x] or None, a.limit, a.attempts)
        (outd / "report.md").write_text(rtllm.report(res), encoding="utf-8")
        (outd / "results.json").write_text(_json_dumps(res), encoding="utf-8")
        rows = res["rows"]
        print(f"RTLLM：{sum(r['func'] for r in rows)}/{len(rows)} 題功能通過 → {outd / 'report.md'}")
        return
    if a.cmd in ("solve", "challenge"):
        import json as _json
        c = cfg()
        out = os.environ.get("GITHUB_OUTPUT")
        if a.cmd == "solve":
            if not a.issue_json:
                sys.exit("solve 需要 --issue-json")
            issue = _json.loads(Path(a.issue_json).read_text(encoding="utf-8"))
        elif a.issue_id:
            issue, md = _load_issue_for_rerun(a.issue_id)
        elif a.selftest:
            issue = solver_agent.selftest_issue(a.selftest, date)
            Path(ROOT_ISSUES()).mkdir(parents=True, exist_ok=True)
        else:
            text = Path(a.spec_file).read_text(encoding="utf-8") if a.spec_file else a.spec_text
            if a.mode == "user" and not text.strip():
                sys.exit("user 模式需要 --spec-file 或 --spec-text")
            try:
                issue = issue_agent.generate(get_llm(a.mock, Ledger("issue", c["budget"]["issue_tokens"])), a.mode, a.domain, text,
                                             a.min_difficulty or c["issue"]["min_difficulty"], date)
            except BudgetExceeded as ex:
                sys.exit(f"出題階段今日 token 額度用完：{ex}\n→ 明天（UTC 日）重置；或在 repo Variable 設 IC_ISSUE_TOKENS（例如 60000）臨時調高")
            md = issue_agent.save(issue)
            print(f"出題：{issue['id']} [{issue['domain']}] {issue['title']} validated={issue['validated']}")
        res = solver_agent.solve(get_llm(a.mock, Ledger("solve", c["budget"]["solve_tokens"])), issue)
        d = solver_agent.save(res, issue)
        print(f"驗收：{issue['id']} {'PASS' if res['passed'] else 'FAIL'}（{res['attempts']} 輪）→ {d}/report.md")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write(f"solution_dir={d}\npassed={str(res['passed']).lower()}\n")
                if a.cmd == "challenge" and not a.selftest:
                    f.write(f"issue_file={md}\nissue_title={issue['id']} {issue['title']}\nissue_domain={issue['domain']}\n")
        return
    if a.cmd == "mail":
        if a.solution_dir:
            sys.exit(mailer.mail_solution(a.solution_dir, a.dry_run))
        sys.exit(mailer.mail_issue(a.issue_file, a.dry_run) if a.issue_file else mailer.mail(a.day or 1, a.dry_run))
    n = {"day1": 1, "day2": 2}.get(a.cmd)
    if a.cmd == "auto":
        prog = rw_json(STATE / "progress.json", {}) or {}
        n = 1 if "day1" not in prog else (2 if "day2" not in prog else 0)
        if not n:
            print("兩天流程都已完成；要重跑請刪除 state/progress.json")
            return
        if n == 2 and prog["day1"] == date.isoformat() and not os.environ.get("ALLOW_SAME_DAY"):
            print("Day 1 今天剛跑完；Day 2 排到明天（設 ALLOW_SAME_DAY=1 可立刻接著跑）")
            n = 0
    if a.plan or not n:
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write(f"day={n}\n")
        print(f"day={n}")
        return
    run_day(n, a.mock, date)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"day={n}\n")


if __name__ == "__main__":
    main()
