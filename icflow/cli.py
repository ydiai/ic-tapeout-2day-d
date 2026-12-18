from __future__ import annotations

import argparse
from pathlib import Path
import datetime as dt
import os
import sys

from . import day1, day2, issue_agent, mailer, solver_agent
from .common import STATE, cfg, rw_json, wjson
from .ledger import Ledger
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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="icflow")
    ap.add_argument("cmd", choices=["day1", "day2", "auto", "mail", "issue", "solve", "challenge"])
    ap.add_argument("--mode", choices=["auto", "user"], default="auto", help="issue 指令：auto=agent 自主出題；user=使用者提供規格")
    ap.add_argument("--domain", choices=issue_agent.DOMAINS)
    ap.add_argument("--issue-json", help="solve 指令：issue 的 .json 路徑")
    ap.add_argument("--solution-dir", help="mail 指令：寄出驗收結果資料夾")
    ap.add_argument("--selftest", choices=["sp", "sv", "py"], help="challenge --mock：用管線自我測試題（解答真的會被工具驗收）")
    ap.add_argument("--issue-file", help="mail 指令：寄出指定的 issue .md（含 .json 附件）")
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
    if a.cmd in ("solve", "challenge"):
        import json as _json
        c = cfg()
        out = os.environ.get("GITHUB_OUTPUT")
        if a.cmd == "solve":
            if not a.issue_json:
                sys.exit("solve 需要 --issue-json")
            issue = _json.loads(Path(a.issue_json).read_text(encoding="utf-8"))
        elif a.selftest:
            issue = solver_agent.selftest_issue(a.selftest, date)
            Path(ROOT_ISSUES()).mkdir(parents=True, exist_ok=True)
        else:
            text = Path(a.spec_file).read_text(encoding="utf-8") if a.spec_file else a.spec_text
            if a.mode == "user" and not text.strip():
                sys.exit("user 模式需要 --spec-file 或 --spec-text")
            issue = issue_agent.generate(get_llm(a.mock, Ledger("issue", c["budget"]["issue_tokens"])), a.mode, a.domain, text,
                                         a.min_difficulty or c["issue"]["min_difficulty"], date)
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
