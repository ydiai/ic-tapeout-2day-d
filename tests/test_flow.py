import os, shutil, struct, subprocess, sys
from pathlib import Path
import pytest

SRC = Path(__file__).resolve().parents[1]
need = pytest.mark.skipif(not all(shutil.which(t) for t in ("iverilog", "verilator", "yosys", "ngspice")), reason="缺模擬工具")


def run(root, *args, env=None):
    e = {**os.environ, "IC_ROOT": str(root), "PYTHONPATH": str(SRC), **(env or {})}
    return subprocess.run([sys.executable, "-m", "icflow", *args], cwd=SRC, env=e, capture_output=True, text=True)


@need
def test_day1_day2_mock_and_mail(tmp_path):
    r = run(tmp_path, "day1", "--mock", "--date", "2026-12-17")
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("[PASS") == 7, r.stdout
    assert (tmp_path / "deliverables/04_rtl/sar_ctrl.v").exists() and (tmp_path / "deliverables/05_verification/Coverage_Report.md").exists()
    assert "Day 2" in run(tmp_path, "auto", "--date", "2026-12-17").stdout          # 同天不連跑
    r = run(tmp_path, "auto", "--date", "2026-12-18", "--mock")
    assert r.returncode == 0 and "#8 DFT" in r.stdout and "[SKIPPED] #9" in r.stdout    # 沒有 OpenLane 時不假造 layout
    assert not list((tmp_path / "deliverables/11_tapeout").glob("*.gds"))
    assert "兩天流程都已完成" in run(tmp_path, "auto", "--date", "2026-12-19").stdout
    for d in (1, 2):
        out = run(tmp_path, "mail", "--day", str(d), "--dry-run").stdout
        assert f"Day {d}" in out and f"ic-day{d}-deliverables.zip" in out


def test_ledger_blocks_over_budget(tmp_path, monkeypatch):
    monkeypatch.setenv("IC_ROOT", str(tmp_path)); sys.path.insert(0, str(SRC))
    import importlib, icflow.common as cm, icflow.ledger as lg
    importlib.reload(cm); importlib.reload(lg)
    L = lg.Ledger("day1", 1000)
    L.check(900); L.charge(900)
    with pytest.raises(lg.BudgetExceeded):
        L.check(200)


def test_signoff_checks_unknown_is_not_pass(tmp_path, monkeypatch):
    monkeypatch.setenv("IC_ROOT", str(tmp_path)); sys.path.insert(0, str(SRC))
    from icflow import day2
    good = {"timing__setup__ws": 1.2, "timing__setup__ws__corner:ss": 0.3, "timing__hold__ws": 0.1, "magic__drc_error__count": 0,
            "design__lvs_error__count": 0, "ir__voltage__worst": 1.79}
    rows = {r["item"]: r for r in day2.checks(good, 1.8)}
    assert rows["setup WNS ≥ 0 (ns)"]["value"] == 0.3 and rows["setup WNS ≥ 0 (ns)"]["status"] == "PASS"
    assert rows["IR drop < 5% VDD"]["status"] == "PASS"
    bad = day2.checks({"timing__setup__ws": -0.2, "magic__drc_error__count": 3}, 1.8)
    st = {r["item"]: r["status"] for r in bad}
    assert st["setup WNS ≥ 0 (ns)"] == "FAIL" and st["DRC (Magic) = 0"] == "FAIL"
    assert st["LVS errors = 0"] == "UNKNOWN" and st["hold WNS ≥ 0 (ns)"] == "UNKNOWN"   # 缺 key 不是 PASS


def test_gds_bbox_and_yield(tmp_path, monkeypatch):
    monkeypatch.setenv("IC_ROOT", str(tmp_path)); sys.path.insert(0, str(SRC))
    from icflow import openlane_run as ol, day2
    def rec(rt, dt, body=b""):
        return struct.pack(">HBB", 4 + len(body), rt, dt) + body
    def real(x):  # excel-64 real
        e = 0
        while x >= 1: x /= 16; e += 1
        while x < 1 / 16: x *= 16; e -= 1
        return bytes([64 + e]) + int(x * (1 << 56)).to_bytes(7, "big")
    g = rec(0, 2, b"\x00\x03") + rec(3, 5, real(1e-3) + real(1e-9)) + rec(8, 0) + \
        rec(0x10, 3, struct.pack(">8i", 0, 0, 100000, 0, 100000, 50000, 0, 50000)) + rec(0x11, 0)   # 100 x 50 um（1nm db）
    p = tmp_path / "x.gds"; p.write_bytes(g)
    w, h = ol.gds_bbox_um(p)
    assert abs(w - 100) < 0.5 and abs(h - 50) < 0.5
    assert 0 < day2.murphy(1e-4, 0.1) <= 1 and day2.murphy(0, 0.1) == 1


@need
def test_faultsim_and_failing_stage_is_guarded(tmp_path):
    sys.path.insert(0, str(SRC))
    from icflow import faultsim
    r = run(tmp_path, "day1", "--mock", "--date", "2026-12-17")
    j = tmp_path / "work/netlist.json"
    res = faultsim.analyze(j, "sar_ctrl")
    assert res["faults"] > 100 and res["coverage_pct"] > 90
    # day2 在沒有 day1 產物的目錄執行：DFT 應該 SKIPPED 而不是整天崩潰
    empty = tmp_path / "empty"; empty.mkdir()
    r = run(empty, "day2", "--mock", "--date", "2026-12-18")
    assert r.returncode == 0 and "[SKIPPED] #8" in r.stdout


@need
def test_rtl_repair_and_reference_fallback(tmp_path):
    code = r'''
import sys, json
sys.path.insert(0, %r)
from icflow import day1
from icflow.common import cfg, TEMPLATES
good = (TEMPLATES / "rtl_reference.v").read_text()
bad = good.replace("nd | (8'h01 << (bitn - 3'd1))", "nd")   # 少了試探下一位元 → 黃金 TB 必 fail
class L:
    def __init__(s, seq): s.seq, s.n = seq, 0
    def complete(s, sy, u, max_tokens=0, tag=""):
        s.n += 1; return "```verilog name=sar_ctrl.v\n" + s.seq[min(s.n - 1, len(s.seq) - 1)] + "```"
llm = L([bad, good]); st = day1.rtl(cfg(), llm, False)
print("A", st.status, llm.n, st.metrics["used_reference_rtl"])
llm = L([bad]); st = day1.rtl(cfg(), llm, False)
print("B", st.status, llm.n, st.metrics["used_reference_rtl"])
''' % str(SRC)
    r = subprocess.run([sys.executable, "-c", code], env={**os.environ, "IC_ROOT": str(tmp_path)}, capture_output=True, text=True)
    assert "A PASS 2 False" in r.stdout, r.stdout + r.stderr          # 第二輪修好
    assert "B PARTIAL 4 True" in r.stdout, r.stdout + r.stderr        # 四輪都壞 → 參考 RTL，且明確標 PARTIAL


# ---------------------------------------------------------------- issue_generator_agent
def _issue_mod(tmp_path, monkeypatch):
    monkeypatch.setenv("IC_ROOT", str(tmp_path)); sys.path.insert(0, str(SRC))
    import importlib, icflow.common as cm, icflow.issue_agent as ia
    importlib.reload(cm); importlib.reload(ia)
    return ia


def _issue(**kw):
    base = {"title": "T", "domain": "analog", "theme": "x", "scenario": "s", "difficulty": 4, "process_assumption": "p",
            "specs": [{"name": f"m{i}_db", "op": ">=", "target": 10 + i, "unit": "dB"} for i in range(4)],
            "corners": ["a", "b", "c"], "constraints": ["c"], "tradeoffs": ["t"], "pitfalls": ["p1", "p2"],
            "acceptance": {"tool": "ngspice", "testbench_sketch": "x", "metrics": ["m0_db", "m1_db"]},
            "deliverables": ["d"], "solver_format": "sp"}
    base.update(kw); return base


def test_issue_validation_rules(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    assert ia.validate(_issue(), 4) == []
    assert any("低於下限" in e for e in ia.validate(_issue(difficulty=2), 4))
    assert any("不存在" in e for e in ia.validate(_issue(acceptance={"tool": "ngspice", "testbench_sketch": "x", "metrics": ["nope"]}), 4))
    bad = _issue(); bad["specs"][0] = {"name": "pm_deg", "op": ">=", "target": 200, "unit": "deg"}
    assert any("超出合理範圍" in e for e in ia.validate(bad, 4))
    assert any("pitfalls" in e for e in ia.validate(_issue(pitfalls=["only one"]), 4))
    w = ia.consistency_warnings(_issue(specs=[{"name": "sndr_db", "op": ">=", "target": 50, "unit": "dB"}, {"name": "enob_bits", "op": ">=", "target": 10, "unit": "bit"}]))
    assert w and "ENOB" in w[0]


class _Seq:
    def __init__(self, items): self.items, self.n, self.prompts = items, 0, []
    def complete(self, s, u, max_tokens=0, tag=""):
        import json
        self.prompts.append(u); self.n += 1
        it = self.items[min(self.n - 1, len(self.items) - 1)]
        return it if isinstance(it, str) else "```json\n" + json.dumps(it, ensure_ascii=False) + "\n```"


def test_issue_auto_retry_dedup_and_rotation(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    easy, good = _issue(difficulty=2), _issue(title="Totally different title about LDO")
    llm = _Seq(["not json at all", easy, good])
    i = ia.generate(llm, "auto", None, "", 4)
    assert llm.n == 3 and i["validated"] and "低於下限" in llm.prompts[2]
    ia.save(i)
    i2 = ia.generate(_Seq([_issue(title="Totally different title about LDO")]), "auto", None, "", 4)
    assert not i2["validated"] and any("過於相似" in w for w in i2["warnings"])      # 重複題不會被標成通過
    assert i2["domain"] != i["domain"]                                                  # domain 輪替


def test_issue_user_mode_keeps_user_numbers(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    text = "LDO：undershoot ≤ 50 mV，PSRR ≥ 40 dB，Iq ≤ 80 uA，PM ≥ 55 deg"
    drop = _issue(); drop["specs"][0] = {"name": "undershoot_mv", "op": "<=", "target": 60, "unit": "mV"}   # LLM 偷改成 60
    fixed = _issue(specs=[{"name": "undershoot_mv", "op": "<=", "target": 50, "unit": "mV"}, {"name": "psrr_db", "op": ">=", "target": 40, "unit": "dB"},
                          {"name": "iq_ua", "op": "<=", "target": 80, "unit": "uA"}, {"name": "pm_deg", "op": ">=", "target": 55, "unit": "deg"}],
                  acceptance={"tool": "ngspice", "testbench_sketch": "x", "metrics": ["undershoot_mv"]})
    llm = _Seq([drop, fixed])
    i = ia.generate(llm, "user", "analog", text, 4)
    assert llm.n == 2 and i["validated"] and i["specs"][0]["target"] == 50
    # YAML 結構化規格：原封不動鎖定，LLM 無法更動
    y = "domain: rf\nspecs:\n  - {name: nf_db, op: '<=', target: 1.9, unit: dB}\n  - {name: s21_db, op: '>=', target: 17, unit: dB}\n  - {name: s11_db, op: '<=', target: -12, unit: dB}\n  - {name: iip3_dbm, op: '>=', target: -6, unit: dBm}\n"
    liar = _issue(domain="rf", acceptance={"tool": "ngspice", "testbench_sketch": "x", "metrics": ["nf_db"]})
    i = ia.generate(_Seq([liar]), "user", None, y, 4)
    assert i["domain"] == "rf" and [s["target"] for s in i["specs"]] == [1.9, 17, -12, -6]


def test_issue_cli_mock_and_topic_export(tmp_path):
    r = run(tmp_path, "issue", "--mock", "--domain", "rf", "--date", "2026-12-17")
    assert r.returncode == 0 and "validated=True" in r.stdout, r.stdout + r.stderr
    import json
    t = json.loads((tmp_path / "issues/ISS-20261217-001.topic.json").read_text(encoding="utf-8"))
    assert t["specs"] and all({"name", "op", "target"} <= set(s) for s in t["specs"])
    r = run(tmp_path, "issue", "--mock", "--mode", "user", "--spec-text", "", "--date", "2026-12-17")
    assert r.returncode != 0


# ------------------------------------------------------------- solver / verifier
def _sa(tmp_path, monkeypatch):
    monkeypatch.setenv("IC_ROOT", str(tmp_path)); sys.path.insert(0, str(SRC))
    import importlib, icflow.common as cm, icflow.solver_agent as sa
    importlib.reload(cm); importlib.reload(sa)
    return sa


class _Fixed:
    def __init__(self, outs): self.outs, self.n, self.prompts = outs, 0, []
    def complete(self, s, u, max_tokens=0, tag=""):
        self.prompts.append(u); self.n += 1; return self.outs[min(self.n - 1, len(self.outs) - 1)]


def _sp(body_rc="1k", c="159n", extra=""):
    return ("```spice name=solution.sp\n.param VDD_SCALE=1.0\n.temp 27\nV1 in 0 DC {VDD_SCALE} AC 1\nR1 in out " + body_rc + "\nC1 out 0 " + c +
            "\n.control\nac dec 50 10 100k\nmeas ac f3db_hz when vdb(out)=-3.0103\nmeas ac dc_gain_db find vdb(out) at=10\n"
            "let vout_ratio = 10^(dc_gain_db/20)\nlet settle_dummy_x = vout_ratio/vout_ratio\n" + extra +
            "echo \"RESULT vout_ratio = $&vout_ratio\"\necho \"RESULT settle_dummy_x = $&settle_dummy_x\"\nquit\n.endc\n.end\n```")


@need
def test_solver_passes_and_repairs(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    import datetime as dt
    iss = sa.selftest_issue("sp", dt.date(2026, 12, 17))
    llm = _Fixed([_sp(c="500n"), _sp()])                       # 第一輪 f3db≈318Hz 不達標，第二輪修好
    r = sa.solve(llm, iss)
    assert r["passed"] and r["attempts"] == 2 and "最差" in llm.prompts[1] and "f3db_hz" in llm.prompts[1]
    d = sa.save(r, iss)
    assert "全部 spec 在最差情境下 PASS" in (d / "report.md").read_text(encoding="utf-8")


@need
def test_solver_rejects_hardcoded_results(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    import datetime as dt
    iss = sa.selftest_issue("sp", dt.date(2026, 12, 17))
    cheat = _sp(c="500n").replace('echo "RESULT vout_ratio = $&vout_ratio"', 'echo "RESULT f3db_hz = 1000"')   # 硬寫答案
    r = sa.solve(_Fixed([cheat]), iss, max_attempts=1)
    assert not r["passed"] and any("硬寫" in x for x in r["best"]["static"])
    miss = _sp().replace(".temp 27\n", "")
    r = sa.solve(_Fixed([miss]), iss, max_attempts=1)
    assert not r["passed"] and any(".temp" in x for x in r["best"]["static"])
    r = sa.solve(_Fixed(["```python name=solution.py\nimport os\nSEED=1\n```"]), sa.selftest_issue("py", dt.date(2026, 12, 17)), max_attempts=1)
    assert any("不允許" in x for x in r["best"]["static"])


@need
def test_worst_case_across_corners_and_unknown(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    specs = [{"name": "a", "op": ">=", "target": 10}, {"name": "b", "op": "<=", "target": 5}, {"name": "c", "op": "between", "target": [1, 2]}, {"name": "d", "op": ">=", "target": 1}]
    runs = [{"ok": True, "results": {"a": 12, "b": 4, "c": 1.5}}, {"ok": True, "results": {"a": 9, "b": 6, "c": 1.2}}, {"ok": True, "results": {"a": 11, "b": 3, "c": 2.4}}]
    rows = {r["name"]: r for r in sa.judge(specs, runs)}
    assert rows["a"]["worst"] == 9 and rows["a"]["status"] == "FAIL"      # 取最差 corner
    assert rows["b"]["worst"] == 6 and rows["b"]["status"] == "FAIL"
    assert rows["c"]["status"] == "FAIL" and rows["d"]["status"] == "UNKNOWN"   # 沒輸出 ≠ PASS


@need
def test_challenge_cli_end_to_end(tmp_path):
    for fmt in ("sp", "sv", "py"):
        r = run(tmp_path, "challenge", "--mock", "--selftest", fmt, "--date", "2026-12-17")
        assert r.returncode == 0 and "PASS（1 輪）" in r.stdout, r.stdout + r.stderr
    r = run(tmp_path, "challenge", "--mock", "--domain", "analog", "--date", "2026-12-17")      # mock 解答與 mock 題目不對應 → 必須 FAIL，不會硬過
    assert "FAIL（3 輪）" in r.stdout, r.stdout
    r = run(tmp_path, "mail", "--solution-dir", str(tmp_path / "solutions/ISS-20261217-SELFTEST-sv"), "--dry-run")
    assert "PASS" in r.stdout and "solution.zip" in r.stdout


# ───────── 多供應商 fallback ─────────
def _fb(monkeypatch, tmp_path, responses, order="groq,gemini,openrouter,mistral"):
    """responses: {provider_host_keyword: [(status, headers, body), ...]}；依 URL 判斷供應商。"""
    import json as _j
    from icflow import llm as L
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.setenv(k, "x")
    for k in ("IC_MIN_INTERVAL", "GEMINI_MIN_INTERVAL", "OPENROUTER_MIN_INTERVAL", "MISTRAL_MIN_INTERVAL"):
        monkeypatch.setenv(k, "0")
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "providers.json")
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    calls = []

    def fake(url, headers, payload, timeout=120.0):
        name = next(n for n, c in L.PROVIDERS.items() if c["url"] == url)
        calls.append((name, payload["model"]))
        q = responses.get(name, [])
        return q.pop(0) if q else (500, {}, "boom")
    monkeypatch.setattr(L, "_http_post", fake)

    class Led:
        used = 0
        def check(self, e): pass
        def charge(self, n): self.used += n
    return L, L.FallbackLLM(Led(), order), calls, _j


def _ok(j, text="hello", tok=42):
    return 200, {}, j.dumps({"choices": [{"message": {"content": text}}], "usage": {"total_tokens": tok}})


def test_fallback_order_groq_tpd_then_gemini(monkeypatch, tmp_path):
    import json as j
    tpd = (429, {}, '{"error":{"message":"Rate limit reached ... tokens per day (TPD): Limit 200000, try again in 17m3s"}}')
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"groq": [tpd], "gemini": [_ok(j, "from gemini")]})
    assert llm.complete("s", "u", 100, "t") == "from gemini"
    assert [c[0] for c in calls] == ["groq", "gemini"]
    # 同日重新建立：Groq 已標記耗盡（state 持久化）
    llm2 = L.FallbackLLM(llm.ledger, "groq,gemini,openrouter,mistral")
    assert "groq" in llm2.state["dead"]


def test_fallback_full_chain_to_mistral(monkeypatch, tmp_path):
    import json as j
    monkeypatch.setenv("GEMINI_MODEL", "gemini-x")
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {
        "groq": [(429, {}, "tokens per day (TPD) exceeded")],
        "gemini": [(429, {}, "RESOURCE_EXHAUSTED: quota exceeded per day")],
        "openrouter": [(402, {}, "payment required")],
        "mistral": [_ok(j, "from mistral")]})
    assert llm.complete("s", "u", 100, "t") == "from mistral"
    assert [c[0] for c in calls] == ["groq", "gemini", "openrouter", "mistral"]
    assert llm.last_provider == "mistral"


def test_all_exhausted_raises_budget_exceeded(monkeypatch, tmp_path):
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {n: [(402, {}, "no")] for n in L_names()})
    with pytest.raises(L.BudgetExceeded):
        llm.complete("s", "u", 100, "t")


def L_names():
    return ["groq", "gemini", "openrouter", "mistral"]


def test_per_minute_429_retries_same_provider(monkeypatch, tmp_path):
    import json as j
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"gemini": [(429, {"Retry-After": "2"}, "Quota exceeded per minute"), _ok(j, "ok")]}, "gemini")
    assert llm.complete("s", "u", 100, "t") == "ok"
    assert [c[0] for c in calls] == ["gemini", "gemini"]


def test_big_prompt_skips_groq(monkeypatch, tmp_path):
    import json as j
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"gemini": [_ok(j, "big")]})
    assert llm.complete("x" * 20000, "u", 1000, "t") == "big"
    assert [c[0] for c in calls] == ["gemini"]


def test_openrouter_daily_cap_and_missing_keys(monkeypatch, tmp_path):
    import json as j
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"openrouter": [_ok(j, "a")] * 3}, "openrouter")
    monkeypatch.setenv("OPENROUTER_DAILY_REQUESTS", "2")
    llm = L.FallbackLLM(llm.ledger, "openrouter")
    llm.complete("s", "u", 50, "t"); llm.complete("s", "u", 50, "t")
    with pytest.raises(L.BudgetExceeded):
        llm.complete("s", "u", 50, "t")
    monkeypatch.delenv("GEMINI_API_KEY"); monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.delenv("OPENROUTER_API_KEY"); monkeypatch.delenv("MISTRAL_API_KEY")
    with pytest.raises(SystemExit):
        L.FallbackLLM(llm.ledger)


def test_empty_content_falls_through(monkeypatch, tmp_path):
    import json as j
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"groq": [_ok(j, "")], "gemini": [_ok(j, "real")]})
    assert llm.complete("s", "u", 100, "t") == "real"


def test_issue_normalize_llm_shapes(tmp_path, monkeypatch):
    """真實 LLM 會把 constraints 寫成 dict、tradeoffs 寫成字串 → 不可在 save/render 炸掉。"""
    from icflow import issue_agent as ia
    from icflow.llm import MockLLM
    import json, re
    raw = MockLLM().complete("", "domain=analog", 100, "issue#1")
    i = json.loads(re.search(r"```json\n(.*)\n```", raw, re.S).group(1))
    i["constraints"] = {"area": "<0.02mm2", "power": "<1mW", "pins": ["vin", "vout"]}
    i["tradeoffs"] = "- A 對 B\n- C 對 D"
    i["scenario"] = ["第一段", "第二段"]
    i["acceptance"]["metrics"] = ", ".join(i["acceptance"]["metrics"])
    i.update(id="ISS-TEST", source="auto", date="2026-12-18", validated=True, warnings=[])
    ia.validate(i, 1)
    assert all(isinstance(x, str) for x in i["constraints"]) and len(i["tradeoffs"]) == 2
    assert "area: <0.02mm2" in i["constraints"][0]
    assert "；" in ia.to_circuit_topic(i)["brief"]
    assert "硬限制" in ia.render_md(i)


def test_empty_length_retries_with_bigger_budget_and_low_reasoning(monkeypatch, tmp_path):
    import json as j
    from icflow import llm as L
    empty = (200, {}, j.dumps({"choices": [{"message": {"content": ""}, "finish_reason": "length"}], "usage": {"total_tokens": 1500}}))
    ok = (200, {}, j.dumps({"choices": [{"message": {"content": "答案"}, "finish_reason": "stop"}], "usage": {"total_tokens": 9}}))
    monkeypatch.setenv("GROQ_API_KEY", "x"); monkeypatch.setenv("IC_MIN_INTERVAL", "0")
    for k in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "p.json"); monkeypatch.setattr(L.time, "sleep", lambda s: None)
    seen = []
    q = [empty, ok]
    monkeypatch.setattr(L, "_http_post", lambda url, h, p, timeout=120.0: (seen.append(dict(p)), q.pop(0))[1])

    class Led:
        def check(self, e): pass
        def charge(self, n): pass
    assert L.FallbackLLM(Led(), "groq").complete("s", "u", 1500, "t") == "答案"
    assert seen[0]["reasoning_effort"] == "low" and seen[1]["max_tokens"] == 3000


def test_dup_devices_and_ngspice_hint():
    from icflow import solver_agent as sa
    src = "* t\nRL outp out 1k\nrl outn out 1k\n.subckt a x y\nR1 x y 1\n.ends\nR1 a b 1\n.control\nrun\n.endc\n"
    d = sa.dup_devices(src)
    assert len(d) == 1 and d[0].startswith("rl")
    log = "Circuit: x\n\nError on line 30 or its substitute:\n  rl outn out 1k\ndevice already exists, bail out\n"
    assert "rl outn out 1k" in sa.ngspice_hint(log)


def test_equality_spec_becomes_tolerance_band_and_unit_suffix_check():
    from icflow import issue_agent as ia
    from icflow.llm import MockLLM
    import json, re
    raw = MockLLM().complete("", "domain=rf", 100, "issue#1")
    i = json.loads(re.search(r"```json\n(.*)\n```", raw, re.S).group(1))
    i["specs"][0] = {"name": "rf_frequency_ghz", "op": "==", "target": 2.4, "unit": "GHz", "cond": "x"}
    i["specs"][1] = {"name": "power_consumption_mv", "op": "<=", "target": 30, "unit": "mW", "cond": "x"}
    errs = ia.validate(i, 1)
    assert i["specs"][0]["op"] == "between" and "2.4" in i["specs"][0]["cond"]
    assert not any("rf_frequency_ghz" in e for e in errs)
    assert any("power_consumption_mv" in e and "不一致" in e for e in errs)


def test_shipped_spec_files_parse_and_numbers_consistent():
    from pathlib import Path
    from icflow import issue_agent as ia
    files = sorted((Path(__file__).resolve().parents[1] / "specs").glob("*.yaml"))
    assert len(files) >= 3
    for f in files:
        t = f.read_text(encoding="utf-8")
        sp, dom = ia._user_specs_from_yaml(t)
        assert sp and dom in ia.DOMAINS and len(sp) >= 4
        assert ia.user_numbers_ok(t, {"specs": sp}) == []


def test_ngspice_hint_collects_errors_and_empty_results():
    from icflow import solver_agent as sa
    log = "Error: no such vector as mag(v(out)).\n\nError: measure  f3db  find(AT) : out of interval\nRESULT f3db_khz = \nRESULT x = 1\n"
    h = sa.ngspice_hint(log)
    assert "mag(v(out))" in h and "RESULT 的值是空的" in h and "vdb" in h


def test_solver_prompt_has_verified_meas_idioms():
    from icflow import solver_agent as sa
    assert "meas ac f3 when vdb(out)=$&tgt" in sa.SYSTEM and "沒有 mag()" in sa.SYSTEM


def test_dup_devices_ignores_control_words_outside_control_block():
    from icflow import solver_agent as sa
    src = "* t\nR1 a b 1k\nlet x = 1\nlet y = 2\nmeas tran a max v(a)\nmeas tran b max v(b)\necho hi\nL1 a b 1u\nRbias a 0 1k\nrbias b 0 2k\n"
    d = sa.dup_devices(src)
    assert len(d) == 1 and d[0].startswith("rbias")


def test_vdd_scale_must_be_in_braces():
    from icflow import solver_agent as sa
    lines = ["* t", ".param VDD_SCALE=1.0", ".temp 27", "@@", "R1 a 0 1k", ".control", "run",
             'echo "RESULT x = $&x"', "quit", ".endc", ".end"]
    mk = lambda v: "\n".join(v if l == "@@" else l for l in lines)
    bad = sa.static_checks({"solution.sp": mk("Vdd vdd 0 DC 1.8*VDD_SCALE")}, "sp", ["x"])
    good = sa.static_checks({"solution.sp": mk("Vdd vdd 0 DC {1.8*VDD_SCALE}")}, "sp", ["x"])
    assert any("大括號" in x for x in bad) and not any("大括號" in x for x in good)


def test_singular_matrix_hint_and_hardcoded_let_rejected():
    from icflow import solver_agent as sa
    h = sa.ngspice_hint("Warning: singular matrix:  check node n1\nWarning: singular matrix:  check node n1\n")
    assert "n1" in h and "直流路徑" in h
    src = "* t\n.param VDD_SCALE=1.0\n.temp 27\nR1 a 0 1k\n.control\nrun\nlet peaking_db = -0.2\nlet atten_db = 80\necho \"RESULT peaking_db = $&peaking_db\"\nquit\n.endc\n.end\n"
    errs = sa.static_checks({"solution.sp": src}, "sp", ["peaking_db", "atten_db"])
    assert sum("硬寫答案" in x for x in errs) == 2


def test_default_provider_order_gemini_first(monkeypatch):
    from icflow import llm as L
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.setenv(k, "x")
    monkeypatch.delenv("IC_PROVIDERS", raising=False)

    class Led:
        def check(self, e): pass
        def charge(self, n): pass
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert [p.uid for p in L.FallbackLLM(Led()).providers] == ["gemini:gemini-3.8-flash", "gemini:gemini-3.6-flash", "groq", "openrouter", "mistral"]
    assert L.PROVIDERS["gemini"]["gap"][1] >= 12      # 免費層 RPM=5 → 每次呼叫至少間隔 12 秒


def test_solver_keeps_best_attempt_and_shows_previous_file(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    import datetime as dt
    iss = sa.selftest_issue("sp", dt.date(2026, 12, 17))
    good_but_off = _sp(c="500n")                    # f3db 不達標，但其他 spec PASS
    broken = "```spice name=solution.sp\n* x\nR1 a 0 1k\n.end\n```"      # 沒有 RESULT
    llm = _Fixed([good_but_off, broken, broken])
    r = sa.solve(llm, iss)
    assert not r["passed"] and r["best"]["attempt"] == 1          # 最佳版保留，不被後面退步的版本覆蓋
    assert "目前最好的一版" in llm.prompts[1] and "500n" in llm.prompts[1]


def test_partial_meas_failure_keeps_valid_results(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    net = ("* t\n.param VDD_SCALE=1.0\n.temp 27\nVin in 0 DC 0 AC 1\nR1 in out 1.5915k\nC1 out 0 10n\n.ac dec 50 1 10meg\n.control\nrun\n"
           "meas ac g0 find vdb(out) at=1\nmeas ac f3 when vdb(out)=-150 cross=last\nlet f3db_khz = f3/1000\n"
           "echo \"RESULT g0_db = $&g0\"\necho \"RESULT f3db_khz = $&f3db_khz\"\nquit\n.endc\n.end\n")
    runs = sa.run_scenarios({"solution.sp": net}, "sp")
    assert all(r["ok"] for r in runs) and abs(runs[0]["results"]["g0_db"]) < 1e-3 and "f3db_khz" not in runs[0]["results"]
    rows = sa.judge([{"name": "g0_db", "op": "between", "target": [-1, 1]}, {"name": "f3db_khz", "op": "between", "target": [9, 11]}], runs)
    assert [r["status"] for r in rows] == ["PASS", "UNKNOWN"]
    assert "UNKNOWN" in sa._feedback([], runs, rows)


# ───────── 範例庫 ─────────
def _libs():
    from icflow import library
    return library.load_all()


def test_library_has_all_four_domains_and_valid_meta():
    libs = _libs()
    assert {m["domain"] for m in libs} >= {"analog", "digital", "mixed", "rf"} and len(libs) >= 10
    for m in libs:
        assert m["format"] in ("sp", "sv", "py") and m["expect"] and m["lessons"] and m["keywords"] and m["code"].strip()


@need
def test_every_library_example_passes_harness_and_expected_ranges(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    for m in _libs():
        files = {f"design.{m['format']}": m["code"]}
        assert sa.static_checks(files, m["format"], list(m["expect"])) == [], m["id"]
        runs = sa.run_scenarios(files, m["format"])
        assert runs and all(r["ok"] for r in runs), (m["id"], [r["log"][-300:] for r in runs if not r["ok"]])
        for r in runs:
            for name, (lo, hi) in m["expect"].items():
                v = r["results"].get(name)
                assert v is not None and lo <= v <= hi, (m["id"], r["scenario"], name, v, (lo, hi))


@need
def test_library_testbenches_catch_injected_bugs(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    libs = {m["id"]: m for m in _libs()}
    uart = libs["digital_uart_tx"]["code"].replace("tx <= shreg[bitn + 1]", "tx <= shreg[bitn]")
    r = sa.run_scenarios({"design.sv": uart}, "sv")[0]["results"]
    assert r["data_errors"] > 0 and r["frame_errors"] > 0
    fifo = libs["digital_sync_fifo"]["code"].replace("wire [AW:0] fill = wptr - rptr;", "wire signed [31:0] fill = wptr - rptr;")
    r = sa.run_scenarios({"design.sv": fifo}, "sv")[0]["results"]
    assert r["data_errors"] > 0 or r["flag_errors"] > 0


def test_library_selection_by_domain_format_and_keywords(monkeypatch):
    from icflow import library
    mk = lambda d, f, t, names=(): {"domain": d, "solver_format": f, "title": t, "theme": "", "scenario": "", "specs": [{"name": n} for n in names]}
    ids = lambda i: [m["id"] for m in library.select(i, 2)]
    assert ids(mk("analog", "sp", "二階低通濾波器", ["f3db_khz"]))[0] == "analog_sallen_key_lpf"
    assert ids(mk("rf", "sp", "Colpitts LC oscillator", ["osc_freq_mhz"]))[0] == "rf_colpitts_bjt"
    assert "rf_lc_oscillator" in ids(mk("rf", "sp", "Colpitts LC oscillator", ["osc_freq_mhz"]))
    assert ids(mk("digital", "sv", "UART serial transmitter"))[0] == "digital_uart_tx"
    assert ids(mk("mixed", "py", "ADC ENOB test"))[0] == "mixed_sar_adc_sndr"
    assert all(m["format"] == "sv" for m in library.select(mk("digital", "sv", "x"), 5))
    txt, used = library.reference_text(mk("rf", "sp", "oscillator"))
    assert used and len(txt) < 9000 and "不可直接抄" in txt
    monkeypatch.setenv("IC_LIBRARY", "0")
    assert library.reference_text(mk("rf", "sp", "oscillator")) == ("", [])


def test_solver_brief_contains_library_reference(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    import datetime as dt
    iss = sa.selftest_issue("sp", dt.date(2026, 12, 17))
    iss["title"] = "低通濾波器 filter"
    llm = _Fixed([_sp()])
    sa.solve(llm, iss, max_attempts=1)
    assert "參考範例庫" in llm.prompts[0] and "analog_sallen_key_lpf" in llm.prompts[0]


def test_viz_library_sallen_key(tmp_path):
    from pathlib import Path
    from icflow import viz
    sp = (Path(__file__).resolve().parent.parent / "library/analog_sallen_key_lpf/design.sp").read_text()
    made = viz.write_all(tmp_path, sp, "t")
    assert "circuit.svg" in made
    assert "<svg" in (tmp_path / "circuit.svg").read_text()
    import shutil
    if shutil.which("ngspice"):
        assert "response.svg" in made


def test_bad_model_type_rejected_and_hinted():
    from icflow import solver_agent as sa
    sp = "* t\n.param VDD_SCALE=1.0\n.temp 27\n.model npn bjt (is=1e-15)\nV1 a 0 1\nR1 a 0 1k\n.end\n"
    st = sa.static_checks({"s.sp": sp}, "sp", [])
    assert any(".model" in x and "bjt" in x for x in st)
    good = sp.replace(".model npn bjt", ".model QN NPN")
    assert not any(".model" in x for x in sa.static_checks({"s.sp": good}, "sp", []))
    assert "NPN" in sa.ngspice_hint("warning, model type mismatch in line\n q1 c out vb npn")


def test_zero_amplitude_contradiction_flagged():
    from icflow import solver_agent as sa
    rows = [{"name": "startup_us", "status": "PASS", "worst": 0.02, "op": "<=", "target": 3, "per_scenario": [0.02]},
            {"name": "vamp_vpp", "status": "FAIL", "worst": 0.0, "op": "between", "target": [0.6, 1.2], "per_scenario": [0.0]}]
    fb = sa._feedback([], [{"ok": True, "scenario": "TT", "log": ""}], rows)
    assert "矛盾" in fb


def test_ledger_resets_daily_and_ignores_legacy(tmp_path, monkeypatch):
    from icflow import ledger as lg
    f = tmp_path / "tokens.json"
    monkeypatch.setattr(lg, "P", f)
    f.write_text('{"solve": 95208, "2000-01-01": {"solve": 99999}}')
    L = lg.Ledger("solve", 100000)
    assert L.used == 0
    L.check(6000)
    L.charge(90000)
    assert lg.Ledger("solve", 100000).used == 90000
    try:
        lg.Ledger("solve", 100000).check(20000)
        assert False
    except lg.BudgetExceeded:
        pass


def test_amplitude_on_supply_node_flagged_and_bad_key_is_exhausted():
    from icflow import solver_agent as sa
    log = "vmax = 1.800000e+00 at= 1e-5\nvmin = 1.800000e+00 at= 2e-5\nvsup = 1.800000e+00 from= 1 to= 2\n"
    rows = [{"name": "vamp_vpp", "status": "FAIL", "worst": 0.0, "op": "between", "target": [0.6, 1.2], "per_scenario": [0.0]}]
    assert "電源" in sa._feedback([], [{"ok": True, "scenario": "TT", "log": log}], rows)


def test_challenge_rerun_by_issue_id(tmp_path):
    r = run(tmp_path, "challenge", "--mock", "--domain", "analog", "--date", "2026-12-17")
    ids = sorted(p.stem for p in (tmp_path / "issues").glob("ISS-*.json") if not p.name.endswith(".topic.json"))
    assert ids, r.stdout + r.stderr
    base = ids[0]
    short = base.split("-")[-1]
    r1 = run(tmp_path, "challenge", "--mock", "--issue-id", short)
    assert r1.returncode == 0 and f"{base}-r1" in r1.stdout, r1.stdout + r1.stderr
    assert (tmp_path / "solutions" / base).exists() and (tmp_path / "solutions" / f"{base}-r1").exists()
    r2 = run(tmp_path, "challenge", "--mock", "--issue-id", base)
    assert f"{base}-r2" in r2.stdout, r2.stdout
    bad = run(tmp_path, "challenge", "--mock", "--issue-id", "ZZZ999")
    assert bad.returncode != 0 and "找不到" in (bad.stdout + bad.stderr)


def test_openlane_dockerized_gets_pty_wrapper(monkeypatch):
    from icflow import openlane_run as ol
    monkeypatch.setattr(ol, "have", lambda t: True)
    w = ol.wrap_tty(["python3", "-m", "openlane", "--dockerized", "--run-tag", "day2", "config.json"])
    assert w[:2] == ["script", "-qefc"] and "--dockerized" in w[2] and w[3] == "/dev/null"
    plain = ["python3", "-m", "openlane", "--run-tag", "day2", "config.json"]
    assert ol.wrap_tty(plain) == plain


def test_find_reports_skips_state_files(tmp_path):
    from icflow import openlane_run as ol
    for n in ("54-openroad-stapostpnr/reports/summary.rpt", "54-openroad-stapostpnr/state_in.json", "03-verilator-lint/process_stats.json",
              "62-magic-drc/reports/drc_violations.magic.rpt", "62-magic-drc/config.json", "62-magic-drc/runtime.txt"):
        f = tmp_path / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x")
    sta = [p.name for p in ol.find_reports(tmp_path, *ol.STEP_KEYS["STA"])]
    drc = [p.name for p in ol.find_reports(tmp_path, *ol.STEP_KEYS["DRC"])]
    assert sta == ["summary.rpt"] and drc == ["drc_violations.magic.rpt"]


def test_collect_package_structure_and_hashes(tmp_path):
    from icflow import openlane_run as ol
    rd = tmp_path / "runs" / "day2"
    for n in ("gds/d.gds", "lef/d.lef", "lib/nom_tt_025C_1v80/d__nom_tt_025C_1v80.lib", "spef/nom_tt_025C_1v80/d.spef", "sdf/nom_tt_025C_1v80/d.sdf",
              "pnl/d.pnl.v", "nl/d.nl.v", "sdc/d.sdc", "def/d.def", "json_h/d.h.json"):
        f = rd / "final" / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x" + n)
    out = ol.collect_package(rd, tmp_path / "pk")
    paths = {o["path"] for o in out}
    assert {"gds/d.gds", "lef/d.lef", "def/d.def", "sdc/d.sdc", "netlist/d.nl.v", "netlist_powered/d.pnl.v"} <= paths
    assert any(p.startswith("spef/") and "nom_tt_025C_1v80__d.spef" in p for p in paths)
    assert not any("json" in p for p in paths) and all(len(o["sha256"]) == 64 for o in out)
    assert ol.collect_package(None, tmp_path / "x") == []


def test_stage_dir_is_cleaned_on_rerun(tmp_path, monkeypatch):
    from icflow import common
    monkeypatch.setattr(common, "DELIV", tmp_path / "deliv")
    s1 = common.Stage(10, "signoff", "t", 2); s1.write("old_state_in.json", "x"); (s1.dir / "sub").mkdir(); (s1.dir / "sub" / "a").write_text("y")
    s2 = common.Stage(10, "signoff", "t", 2)
    assert list(s2.dir.iterdir()) == []
    s2.write("new.rpt", "z")
    keep = common.Stage(10, "signoff", "t", 2, clean=False)
    assert (keep.dir / "new.rpt").exists()


def test_stage6_uses_solver_agent_with_library_cdac(tmp_path, monkeypatch):
    from pathlib import Path
    from icflow import common, day1, solver_agent
    monkeypatch.setattr(common, "DELIV", tmp_path / "deliv")
    monkeypatch.setattr(day1, "WORK", tmp_path / "work")
    monkeypatch.setattr(solver_agent, "SOLUTIONS", tmp_path / "sol", raising=False)
    lib = (Path(__file__).resolve().parent.parent / "library/mixed_cdac_msb/design.sp").read_text()

    class FakeLLM:
        def complete(self, system, user, max_tokens=0, tag=""):
            return "```spice name=solution.sp\n" + lib + "```"
    st = day1.analog({}, FakeLLM(), False)
    assert st.status == "PASS", st.summary
    rep = (st.dir / "SPICE_Report.md").read_text()
    assert "lsb_mv" in rep and "PASS" in rep
    assert (st.dir / "cdac_schematic_netlist.sp").exists() and (st.dir / "circuit.svg").exists()


def test_src_hint_maps_iverilog_lines_and_prompt_is_format_specific():
    from icflow import solver_agent as sa
    files = {"solution.sv": "module m;\n  logic a;\n  assign a ++ = 1;\nendmodule\n"}
    log = "solution.sv:3: syntax error\nsolution.sv:3: error: Malformed statement\n"
    h = sa.src_hint(log, files)
    assert "第 3 行" in h and "assign a ++" in h
    fb = sa._feedback([], [{"ok": False, "scenario": "seed1", "log": log}], [], files)
    assert "assign a ++" in fb
    assert "meas ac" not in sa.system_for("sv") and "meas ac" in sa.system_for("sp")
    assert len(sa.system_for("sv")) < len(sa.SYSTEM) // 2
    assert "不會起振" not in sa.SYSTEM


def test_gemini_dead_flag_follows_pacific_day(monkeypatch, tmp_path):
    from icflow import llm as L
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "providers.json")
    class Led:
        def check(self, e): pass
        def charge(self, n): pass
    for k in ("GEMINI_API_KEY", "GROQ_API_KEY"):
        monkeypatch.setenv(k, "x")
    f = L.FallbackLLM(Led(), "gemini,groq")
    f.state["dead"]["gemini"] = {"why": "quota", "day": f.day_key("gemini")}
    f.state["dead"]["groq"] = "legacy string"
    assert f._is_dead("gemini") == "quota" and f._is_dead("groq")
    f.state["dead"]["gemini"] = {"why": "quota", "day": "2000-01-01"}
    assert f._is_dead("gemini") == ""


def test_gemini_rotates_to_next_model_when_one_model_quota_exhausted(monkeypatch, tmp_path):
    import json as j
    monkeypatch.setenv("GEMINI_MODEL", "m-a,m-b")
    monkeypatch.setenv("GEMINI_MIN_INTERVAL", "0")
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"gemini": [(429, {}, "RESOURCE_EXHAUSTED: You exceeded your current quota, requests per day"), _ok(j, "from b")]},
                           order="gemini,groq")
    assert llm.complete("s", "u", 100, "t") == "from b"
    assert llm.last_provider == "gemini"
    assert "gemini:m-a" in llm.state["dead"] and "gemini:m-b" not in llm.state["dead"]
    assert llm.providers[1].model == "m-b"


def test_gemini_free_tier_unavailable_message_is_explicit(monkeypatch, tmp_path):
    body = '{"error":{"code":403,"message":"The Gemini API free tier is not available for this project. Please set up billing","status":"PERMISSION_DENIED"}}'
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"gemini": [(403, {}, body)], "groq": [_ok(__import__("json"), "from groq")]}, order="gemini,groq")
    monkeypatch.setenv("GEMINI_MODEL", "only-one")
    assert llm.complete("s", "u", 100, "t") == "from groq"
    why = next(v["why"] for k, v in llm.state["dead"].items() if k.startswith("gemini"))
    assert "專案被限制" in why and "計費" in why
    assert "API key 無效" in L.explain_auth_failure("gemini", 400, "please pass a valid api key")


def test_project_level_403_marks_all_gemini_models_dead(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_MODEL", "m-a,m-b")
    body = '{"error":{"message":"The Gemini API free tier is not available for this project."}}'
    L, llm, calls, j = _fb(monkeypatch, tmp_path, {"gemini": [(403, {}, body)], "groq": [_ok(__import__("json"), "g")]}, order="gemini,groq")
    assert llm.complete("s", "u", 100, "t") == "g"
    assert [c[0] for c in calls] == ["gemini", "groq"]
    assert {"gemini:m-a", "gemini:m-b"} <= set(llm.state["dead"])


def test_report_shows_which_llm_answered(tmp_path, monkeypatch):
    sa = _sa(tmp_path, monkeypatch)
    class Tagged(_Fixed):
        last_provider, last_model = "mistral", "mistral-small-latest"
    import datetime
    issue = sa.selftest_issue("sp", datetime.date(2026, 12, 20))
    res = sa.solve(Tagged(["no code block"]), issue, max_attempts=1)
    assert res["history"][0].get("llm") == "mistral/mistral-small-latest"


# ---------------------------------------------------------------- golden FIFO testbench
def _sol_sv():
    return (SRC / "library/digital_sync_fifo/design.sv").read_text(encoding="utf-8")


@need
def test_golden_passes_both_fifo_styles():
    from icflow import golden
    r = golden.check({"design.sv": _sol_sv()}, seeds=(1,))
    assert r["applicable"] and r["ok"], r.get("errors")
    assert "暫存讀出" in r["mode"]
    fw = _sol_sv().replace("output reg [W-1:0] rdata", "output [W-1:0] rdata").replace(
        "if (rd_en && !empty) begin rdata <= mem[rptr[AW-1:0]]; rptr <= rptr + 1; end", "if (rd_en && !empty) begin rptr <= rptr + 1; end"
    ).replace("rdata <= 0; ", "").replace("  always @(posedge clk or negedge rst_n)", "  assign rdata = mem[rptr[AW-1:0]];\n  always @(posedge clk or negedge rst_n)", 1)
    r = golden.check({"design.sv": fw}, seeds=(1,))
    assert r["ok"] and "FWFT" in r["mode"], r.get("errors")


@need
@pytest.mark.parametrize("old,new", [
    ("assign full  = (fill == D);", "assign full  = (fill == D-1);"),
    ("if (wr_en && !full)", "if (wr_en)"),
    ("if (rd_en && !empty)", "if (rd_en)"),
    ("rdata <= mem[rptr[AW-1:0]]; rptr <= rptr + 1;", "rdata <= mem[rptr[AW-1:0]]; rptr <= rptr + 2;"),
    ("begin wptr <= 0; rptr <= 0; rdata <= 0; end", "begin rdata <= 0; end"),          # reset 不清指標
])
def test_golden_catches_mutants(old, new):
    from icflow import golden
    s = _sol_sv()
    assert old in s
    r = golden.check({"design.sv": s.replace(old, new, 1)}, seeds=(1,))
    assert r["applicable"] and not r["ok"], old


def test_golden_not_applicable_for_non_fifo():
    from icflow import golden
    r = golden.check({"x.sv": "module adder(input a, input b, output y); assign y=a&b; endmodule"})
    assert not r["applicable"] and r["ok"]


# ---------------------------------------------------------------- 真 scan 插入 + SAT ATPG
@need
def test_scan_atpg_reference_rtl(tmp_path):
    pytest.importorskip("pysat")
    from icflow import scan_atpg
    r = scan_atpg.run(SRC / "templates/rtl_reference.v", "sar_ctrl", tmp_path)
    assert r["ok"] and r["sat"], r
    assert r["test_cov"] >= 98 and r["aborted"] == 0
    assert r["scan_sim"]["scan_mismatches"] == 0 and r["scan_sim"]["scan_flush_errors"] == 0
    assert r["scan_sim"]["scan_patterns_applied"] == r["patterns"] and r["chain"] > 5
    # 弄壞 scan chain 的一段：掃描模式模擬必須抓到
    import re
    from icflow.common import sh
    v = (tmp_path / "sar_ctrl_scan.v").read_text()
    m = re.search(r"assign (_\d+_) = scan_en \? (\S+) : (\S+);", v)
    (tmp_path / "bad.v").write_text(v.replace(m.group(0), f"assign {m.group(1)} = scan_en ? 1'b0 : {m.group(3)};", 1))
    sh(["iverilog", "-g2012", "-o", "bad.vvp", "bad.v", "scan_tb.sv"], tmp_path, 60)
    out = sh(["vvp", "bad.vvp"], tmp_path, 60)[1]
    assert "scan_mismatches = 0" not in out and "scan_flush_errors = 0" not in out


@need
def test_atpg_proves_redundant_fault_untestable(tmp_path):
    pytest.importorskip("pysat")
    from icflow import scan_atpg
    (tmp_path / "r.v").write_text("module t(input clk, input rst_n, input a, input b, output reg q);\n"
                                  "  wire red = (a & b) | (a & ~b) | ~a;   // 恆為 1 的冗餘邏輯\n"
                                  "  always @(posedge clk or negedge rst_n) if (!rst_n) q <= 0; else q <= red & a;\nendmodule\n")
    r = scan_atpg.run(tmp_path / "r.v", "t", tmp_path / "o")
    assert r["ok"] and r["scan_sim"]["scan_mismatches"] == 0


# ---------------------------------------------------------------- golden：UART / 計數器 / arbiter
CNT_SRC = """module cnt #(parameter W=4)(input clk, input rst_n, input en, output reg [W-1:0] count);
  always @(posedge clk or negedge rst_n) if (!rst_n) count <= 0; else if (en) count <= count + 1;
endmodule
"""
ARB_SRC = """module rr_arb #(parameter N=4)(input clk, input rst_n, input [N-1:0] req, output reg [N-1:0] grant);
  reg [$clog2(N)-1:0] last; integer i; reg found; reg [$clog2(N)-1:0] idx;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin grant <= 0; last <= N-1; end
    else begin
      grant <= 0; found = 0;
      for (i = 1; i <= N; i = i + 1) begin
        idx = (last + i) % N;
        if (!found && req[idx]) begin grant[idx] <= 1'b1; last <= idx; found = 1; end
      end
    end
  end
endmodule
"""


@need
def test_golden_uart_counter_arbiter_pass_and_dispatch():
    from icflow import golden
    uart = (SRC / "library/digital_uart_tx/design.sv").read_text(encoding="utf-8")
    for files, kind, txt in (({"d.sv": uart}, "uart_tx", ""), ({"c.sv": CNT_SRC}, "counter", ""), ({"a.sv": ARB_SRC}, "arbiter", "round robin")):
        r = golden.check(files, seeds=(1,), text=txt)
        assert r["applicable"] and r["ok"] and r["kind"] == kind, (kind, r.get("errors"), r.get("why"))


@need
@pytest.mark.parametrize("which,old,new,txt", [
    ("uart", "assign ready = (state == IDLE);", "assign ready = 1'b1;", ""),
    ("uart", "if (cnt == CPB - 1) begin", "if (cnt == CPB - 2) begin", ""),
    ("uart", "shreg <= {1'b1, data, 1'b0};", "shreg <= {1'b0, data, 1'b0};", ""),
    ("cnt", "else if (en) count <= count + 1;", "else count <= count + 1;", ""),
    ("cnt", "count + 1", "count + 2", ""),
    ("cnt", "if (!rst_n) count <= 0; else", "if (0) count <= 0; else", ""),
    ("arb", "grant <= 0; found = 0;", "grant <= 0; found = 0; grant[0] <= req[0] && req[1];", "round robin"),
    ("arb", "last <= idx;", "last <= N-1;", "round robin"),
    ("arb", "if (!found && req[idx])", "if (!found)", "round robin"),
])
def test_golden_new_kinds_catch_mutants(which, old, new, txt):
    from icflow import golden
    src = {"uart": (SRC / "library/digital_uart_tx/design.sv").read_text(encoding="utf-8"), "cnt": CNT_SRC, "arb": ARB_SRC}[which]
    assert old in src
    r = golden.check({"x.sv": src.replace(old, new, 1)}, seeds=(1,), text=txt)
    assert r["applicable"] and not r["ok"], (which, old)


@need
def test_golden_fixed_priority_arbiter_not_failed_when_fairness_not_required():
    from icflow import golden
    r = golden.check({"a.sv": ARB_SRC.replace("last <= idx;", "last <= N-1;")}, seeds=(1,), text="fixed priority")
    assert r["ok"]


# ---------------------------------------------------------------- RTLLM 評測器（用假的題庫，不連網）
@need
def test_rtllm_evaluator_with_fake_bench(tmp_path):
    from icflow import rtllm
    d = tmp_path / "Control" / "Counter" / "cnt3"
    d.mkdir(parents=True)
    (d / "design_description.txt").write_text("Please act as a verilog designer.\nModule name:  \n    cnt3\nInput ports: clk, rst_n\nOutput: out[2:0]\n")
    good = "module cnt3(input clk, input rst_n, output reg [2:0] out);\n always @(posedge clk or negedge rst_n) if(!rst_n) out<=0; else out<=out+1;\nendmodule\n"
    (d / "verified_cnt3.v").write_text(good.replace("module cnt3", "module verified_cnt3"))
    (d / "testbench.v").write_text("module tb; reg clk=0, rst_n=0; wire [2:0] out; integer e=0;\n cnt3 dut(.clk(clk),.rst_n(rst_n),.out(out)); always #5 clk=~clk;\n"
                                   "initial begin #12 rst_n=1; #24; if (out !== 3) e=e+1; if (e==0) $display(\"===========Your Design Passed===========\"); else $display(\"===========Failed===========\"); $finish; end endmodule\n")
    ds = rtllm.discover(tmp_path)
    assert [x["module"] for x in ds] == ["cnt3"] and ds[0]["category"] == "Control"
    assert all(s["ok"] for s in rtllm.sanity(ds))

    class L:
        def __init__(s, seq): s.seq, s.n = seq, 0
        def complete(s, sy, u, max_tokens=0, tag=""):
            s.n += 1; return "```verilog\n" + s.seq[min(s.n - 1, len(s.seq) - 1)] + "```"
    bad = good.replace("out+1", "out+2")
    r = rtllm.evaluate(L([bad, good]), tmp_path)
    assert r["rows"][0]["func"] and r["rows"][0]["attempts"] == 2
    r = rtllm.evaluate(L([bad]), tmp_path)
    assert not r["rows"][0]["func"]
    assert "0/1" in rtllm.report(r) or "(0.0%)" in rtllm.report(r)


# ---------------------------------------------------------------- LLM 回覆解析（截斷 / 怪副檔名 / 無 fence）
def test_extract_code_variants():
    from icflow.solver_agent import extract_code
    net = "* t\nV1 a 0 1\nR1 a 0 1k\n.tran 1n 1u\n.end\n"
    f, d = extract_code(f"好的\n```spice name=mixer.cir\n{net}```\n", "sp")
    assert list(f) == ["solution.sp"] and not d.get("truncated")
    f, d = extract_code(f"```ngspice\n{net}```", "sp")
    assert f and not d.get("truncated")
    f, d = extract_code(f"```spice name=solution.sp\n{net[:-5]}", "sp")          # 沒收尾 + 沒有 .end ＝ 被截斷
    assert f and d.get("truncated")
    f, d = extract_code(net, "sp")                                                # 完全沒有 fence
    assert f and d.get("no_fence_raw")
    f, d = extract_code("抱歉，我無法……", "sp")
    assert not f and d["fences"] == 0
    f, d = extract_code("```verilog\nmodule a; endmodule\n```", "sv")
    assert f and "solution.sv" in f


def test_solve_reasks_when_reply_is_reasoning_fragment():
    import datetime as dt
    from icflow import solver_agent as sa

    class L:
        calls = 0
        last_finish = "stop"
        def complete(self, system, user, max_tokens=0, tag=""):
            L.calls += 1
            return "= 6.36 (16 dB). This easily satisfies the spec. Let's check noise figure:"
    iss = sa.selftest_issue("sp", dt.date(2026, 12, 21))
    res = sa.solve(L(), iss, max_attempts=2)
    assert L.calls == 4 and not res["passed"]          # 每輪 1 次 + 同輪立即重問 1 次
    assert res["history"][0]["raw"]["chars"] > 0


def test_issue_normalize_names_tool_and_metrics():
    from icflow import issue_agent as ia
    i = {"specs": [{"name": "quiescent_current_µa", "op": "<=", "target": 5, "unit": "µA"},
                   {"name": "temp_coeff_ppm_per_c", "op": "<=", "target": 0.5, "unit": "ppm/°C"}],
         "acceptance": {"tool": "python", "metrics": ["quiescent_current_µa"]}, "solver_format": "sp"}
    ia.normalize(i)
    assert i["specs"][0]["name"] == "quiescent_current_ua"
    assert i["acceptance"]["tool"] == "ngspice"
    assert set(i["acceptance"]["metrics"]) == {"quiescent_current_ua", "temp_coeff_ppm_per_c"}
    errs = [e for e in ia.validate({**i, "title": "t", "domain": "analog", "theme": "bg", "scenario": "s", "process_assumption": "p", "constraints": ["c"], "tradeoffs": ["t"],
                                  "deliverables": ["d"], "difficulty": 5, "corners": ["a", "b", "c"], "pitfalls": ["x", "y"], "specs": i["specs"] * 2}, 4) if "temp_coeff" in e]
    assert errs, "0.5 ppm/°C 的溫漂應被判為不合理"


@need
def test_zero_time_formula_solution_is_rejected_and_noise_specs_not_allowed_for_sv():
    import datetime as dt
    from icflow import solver_agent as sa, issue_agent as ia
    iss = sa.selftest_issue("sv", dt.date(2026, 12, 22))
    names = [m for m in iss["acceptance"]["metrics"]]
    body = "\n".join(f'    $display("RESULT {n} = 1.0");' for n in names)
    code = f"module tb; parameter SEED = 1; initial begin\n{body}\n $finish; end endmodule\n"

    class L:
        last_finish = "stop"
        def complete(self, system, user, max_tokens=0, tag=""):
            return f"```systemverilog name=solution.sv\n{code}```"
    res = sa.solve(L(), iss, max_attempts=1)
    assert not res["passed"]
    assert any("模擬時間為 0" in x or "硬寫" in x for x in res["history"][0]["static"])
    e = ia.validate({"title": "t", "domain": "digital", "theme": "x", "scenario": "s", "process_assumption": "p", "constraints": ["c"], "tradeoffs": ["t"], "deliverables": ["d"],
                     "difficulty": 5, "corners": ["a", "b", "c"], "pitfalls": ["x", "y"], "solver_format": "sv",
                     "specs": [{"name": "vco_phase_noise_db_per_hz", "op": "<=", "target": -100, "unit": "dBc/Hz"}] * 4,
                     "acceptance": {"tool": "iverilog", "metrics": ["vco_phase_noise_db_per_hz"], "testbench_sketch": "x"}}, 4)
    assert any("iverilog 無法量測" in x for x in e)


# ---------------------------------------------------------------- Groq 單次上限：縮 max_tokens / 精簡 prompt，不直接略過
def test_provider_with_cap_uses_compact_prompt(tmp_path, monkeypatch):
    from icflow import llm as L
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "providers.json")
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("IC_PROVIDERS", "groq")
    seen = {}

    class Led:
        def check(self, n): pass
        def charge(self, *a, **k): pass
    r = L.FallbackLLM(Led())
    def fake_call(self, system, user, max_tokens, state):
        seen["len"], seen["mt"] = len(user), max_tokens
        return "ok", 10
    monkeypatch.setattr(L.Provider, "call", fake_call)
    big, small = "x" * 14000, "y" * 6000
    r.complete("s" * 100, big, 2600, compact=small)
    assert seen["len"] == 6000 and seen["mt"] <= 2600
    r.complete("s" * 100, "z" * 11000, 2600)       # 只超一點點 → 縮 max_tokens，不換 prompt
    assert seen["len"] == 11000 and seen["mt"] < 2600


def test_nvidia_zhipu_providers(monkeypatch, tmp_path):
    import json as _j
    from icflow import llm as L
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    for k in ("NVIDIA_API_KEY", "ZHIPU_API_KEY"):
        monkeypatch.setenv(k, "x")
    for k in ("NVIDIA_MIN_INTERVAL", "ZHIPU_MIN_INTERVAL"):
        monkeypatch.setenv(k, "0")
    monkeypatch.delenv("IC_PROVIDERS", raising=False); monkeypatch.delenv("ZHIPU_THINKING", raising=False)
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "providers.json")
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    seen = []
    ok = lambda t: (200, {}, _j.dumps({"choices": [{"message": {"content": t}, "finish_reason": "stop"}], "usage": {"total_tokens": 10}}))
    script = {"nvidia": [(429, {}, '{"error":{"code":"1113","message":"余额不足"}}')],
              "zhipu": [(400, {}, '{"error":{"message":"unknown field thinking"}}'), ok("from glm")]}

    def fake(url, headers, payload, timeout=120.0):
        name = next(n for n, c in L.PROVIDERS.items() if c["url"] == url)
        seen.append((name, "thinking" in payload))
        return script[name].pop(0)
    monkeypatch.setattr(L, "_http_post", fake)

    class Led:
        def check(self, e): pass
        def charge(self, n): pass
    llm = L.FallbackLLM(Led())
    assert [p.uid for p in llm.providers] == ["nvidia:openai/gpt-oss-120b", "zhipu:glm-4.7-flash"]
    assert llm.complete("s", "u", 100, "t") == "from glm"
    assert seen == [("nvidia", False), ("zhipu", True), ("zhipu", False)]     # nvidia 餘額不足→耗盡；zhipu 預設送 thinking，被拒後去掉重試
    assert llm.last_provider == "zhipu" and llm.last_model == "glm-4.7-flash"


def test_nvidia_multi_model(monkeypatch, tmp_path):
    import json as _j
    from icflow import llm as L
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY", "ZHIPU_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("NVIDIA_API_KEY", "x"); monkeypatch.setenv("NVIDIA_MIN_INTERVAL", "0")
    monkeypatch.setenv("NVIDIA_MODEL", "nvidia/a-120b, z-ai/b-flash"); monkeypatch.delenv("IC_PROVIDERS", raising=False)
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "providers.json")
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    ok = (200, {}, _j.dumps({"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}], "usage": {"total_tokens": 5}}))
    seen = []

    def fake(url, headers, payload, timeout=120.0):
        seen.append(payload["model"])
        return (404, {}, "not found") if payload["model"] == "nvidia/a-120b" else ok
    monkeypatch.setattr(L, "_http_post", fake)

    class Led:
        def check(self, e): pass
        def charge(self, n): pass
    llm = L.FallbackLLM(Led())
    assert [p.uid for p in llm.providers] == ["nvidia:nvidia/a-120b", "nvidia:z-ai/b-flash"]
    assert llm.complete("s", "u", 100, "t") == "hi" and seen == ["nvidia/a-120b", "z-ai/b-flash"]
    assert llm.last_model == "z-ai/b-flash"


def test_iverilog_urandom_seed_hint():
    from icflow import solver_agent as S
    h = S.ngspice_hint("solution.sv:31: error: $urandom's seed must be an integer/time variable or a register.")
    assert "integer seed" in h and "$urandom(seed)" in h
    assert "parameter" in S.RULES["sv"] and "integer seed; initial seed = SEED" in S.RULES["sv"]


def test_iverilog_rejects_freq_mtbf_ns_latency_specs_but_allows_cycles(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    def mk(specs):
        return _issue(solver_format="sv", domain="digital", specs=specs,
                      acceptance={"tool": "iverilog", "testbench_sketch": "x", "metrics": [s["name"] for s in specs]})
    ok = [{"name": "latency_cycles", "op": "<=", "target": 4, "unit": "cycles"}, {"name": "data_errors", "op": "==", "target": 0, "unit": "count"},
          {"name": "margin_cycles", "op": "between", "target": [1, 3], "unit": "cycles"}, {"name": "lock_time_ns", "op": "<=", "target": 900, "unit": "ns"}]
    assert not any("iverilog" in e or "MTBF" in e for e in ia.validate(mk(ok), 4))
    bad = [{"name": "write_clock_freq_mhz", "op": "<=", "target": 2000, "unit": "MHz"}, {"name": "fifo_latency_ns", "op": "<=", "target": 1, "unit": "ns"},
           {"name": "mtbf_write_read_cycles", "op": ">=", "target": 1e9, "unit": "cycles"}, {"name": "data_errors", "op": "==", "target": 0, "unit": "count"}]
    e = "\n".join(ia.validate(mk(bad), 4))
    assert "時脈頻率" in e and "ns/ps 延遲" in e and "MTBF" in e


def test_ledger_env_override_and_nvidia_min_tokens(monkeypatch, tmp_path):
    import json as _j
    from icflow import ledger as LG, llm as L
    monkeypatch.setattr(LG, "P", tmp_path / "t.json")
    assert LG.Ledger("issue", 30000).cap == 30000
    monkeypatch.setenv("IC_ISSUE_TOKENS", "60000")
    assert LG.Ledger("issue", 30000).cap == 60000
    monkeypatch.setenv("NVIDIA_API_KEY", "x"); monkeypatch.setenv("NVIDIA_MIN_INTERVAL", "0")
    monkeypatch.setenv("NVIDIA_EXTRA_BODY", '{"foo": 1}')
    monkeypatch.setattr(L, "STATE_FILE", tmp_path / "p.json")
    seen = {}
    def fake(url, headers, payload, timeout=120.0):
        seen.update(payload)
        return 200, {}, _j.dumps({"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {"total_tokens": 9}})
    monkeypatch.setattr(L, "_http_post", fake)
    p = L.Provider("nvidia"); st = {"calls": {}}
    assert p.call("s", "u", 2300, st)[0] == "ok"
    assert seen["max_tokens"] == 4500 and seen["foo"] == 1


def test_hint_zero_state_and_ac_interval():
    from icflow import solver_agent as S
    log = ("vdd   1.8\nptat   0.637055\nctat   0\nsum   0\nref   0\nout   0\n"
           " meas ac psrr_1mhz find vdb(out) at=1meg failed!\nError: measure  psrr_1mhz  find(AT) : out of interval\n")
    h = S.ngspice_hint(log)
    assert "零狀態" in h and "起動電路" in h and ".ac dec 20 1 100meg" in h


def test_nemotron_thinking_off_and_empty_streak_skip(monkeypatch, tmp_path):
    import json as _j
    from icflow import llm as L
    monkeypatch.setenv("NVIDIA_API_KEY", "x"); monkeypatch.setenv("NVIDIA_MIN_INTERVAL", "0")
    monkeypatch.delenv("NVIDIA_EXTRA_BODY", raising=False); monkeypatch.delenv("NVIDIA_THINKING", raising=False)
    monkeypatch.setenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
    monkeypatch.setattr(L.time, "sleep", lambda s: None)
    seen = []
    empty = (200, {}, _j.dumps({"choices": [{"message": {"content": ""}, "finish_reason": "length"}], "usage": {"total_tokens": 5}}))
    okr = (200, {}, _j.dumps({"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {"total_tokens": 5}}))
    script = [(400, {}, "unsupported chat_template_kwargs"), empty, empty, empty, empty, okr]

    def fake(url, headers, payload, timeout=120.0):
        seen.append(dict(payload)); return script.pop(0)
    monkeypatch.setattr(L, "_http_post", fake)
    p = L.Provider("nvidia"); st = {"calls": {}}
    assert seen == [] and True
    # 第一次：帶 enable_thinking=false → 400 → 去掉重試 → 空回應(加倍重試也空) → ProviderError
    try: p.call("s", "u", 100, st)
    except L.ProviderError: pass
    assert seen[0]["chat_template_kwargs"] == {"enable_thinking": False} and "chat_template_kwargs" not in seen[1]
    try: p.call("s", "u", 100, st)
    except L.ProviderError: pass
    n = len(seen)
    try: p.call("s", "u", 100, st); assert False
    except L.ProviderError as e: assert "連續" in str(e)
    assert len(seen) == n          # 連續空回應 2 次後不再發請求


def test_iverilog_lifetime_hint_and_mixed_sv_rejected(tmp_path, monkeypatch):
    from icflow import solver_agent as S
    h = S.ngspice_hint("solution.sv:133: warning: Static variable initialization requires explicit lifetime in this context.\nsolution.sv:238: syntax error\nsolution.sv:238: Syntax in assignment statement l-value.")
    assert "宣告同時給初值" in h and "l-value" in h
    ia = _issue_mod(tmp_path, monkeypatch)
    sp = [{"name": "output_period_jitter_ps", "op": "<=", "target": 15, "unit": "ps"}, {"name": "lock_time_cycles", "op": "<=", "target": 1000, "unit": "cycles"}]
    e = "\n".join(ia.validate(_issue(solver_format="sv", domain="mixed", specs=sp,
                                    acceptance={"tool": "iverilog", "testbench_sketch": "x", "metrics": [s["name"] for s in sp]}), 4))
    assert "抖動" in e and "mixed" not in e


def test_identical_results_across_rounds_trigger_warning():
    import datetime as dt
    from icflow import solver_agent as sa
    iss = sa.selftest_issue("py", dt.date(2026, 12, 22))
    for sp in iss["specs"]:
        sp["op"], sp["target"] = ">=", 1e9
    names = iss["acceptance"]["metrics"]
    code = "SEED = 1\nx = sum(range(3)) * 1.0\n" + "".join(f'print(f"RESULT {n} = {{x}}")\n' for n in names)
    prompts = []

    class L:
        last_finish = "stop"; last_provider = "x"; last_model = "y"
        def complete(self, system, user, max_tokens=0, tag=""):
            prompts.append(user)
            return f"```python name=solution.py\n{code}```"
    res = sa.solve(L(), iss, max_attempts=3)
    assert not res["passed"]
    assert "完全相同" not in prompts[1]            # 第 2 輪的 prompt 還只有一般回饋
    assert "完全相同" in prompts[2]                # 第 3 輪：第 2 輪結果與第 1 輪一樣 → 警告


def test_implausible_values_are_not_pass():
    from icflow import solver_agent as sa
    specs = [{"name": "phase_margin_deg", "op": "between", "target": [52, 68], "unit": "deg"},
             {"name": "lock_time_us", "op": "<=", "target": 1.2, "unit": "us"},
             {"name": "reference_spur_dbc", "op": "<=", "target": -65, "unit": "dBc"},
             {"name": "integrated_jitter_rms_fs", "op": "<=", "target": 350, "unit": "fs"}]
    runs = [{"ok": True, "results": {"phase_margin_deg": 60.0, "lock_time_us": 0.0, "reference_spur_dbc": -200.0, "integrated_jitter_rms_fs": 150.0}}]
    rows = sa.implausible(sa.judge(specs, runs))
    st = {r["name"]: r["status"] for r in rows}
    assert st == {"phase_margin_deg": "PASS", "lock_time_us": "FAIL", "reference_spur_dbc": "FAIL", "integrated_jitter_rms_fs": "PASS"}
    assert "t=0" in rows[1]["why"]
    ok = sa.implausible(sa.judge(specs, [{"ok": True, "results": {"phase_margin_deg": 319.3, "lock_time_us": 0.5, "reference_spur_dbc": -80.0, "integrated_jitter_rms_fs": 100.0}}]))
    assert ok[0]["status"] == "FAIL" and "0~180" in ok[0]["why"]


def test_failed_static_code_is_carried_into_next_prompt():
    import datetime as dt
    from icflow import solver_agent as sa
    iss = sa.selftest_issue("py", dt.date(2026, 12, 22))
    prompts = []

    class L:
        last_finish = "stop"; last_provider = "x"; last_model = "y"
        def complete(self, system, user, max_tokens=0, tag=""):
            prompts.append(user)
            return "```python name=solution.py\nprint('RESULT a = ' + str(1))\n```"     # 缺 SEED → 靜態錯誤
    sa.solve(L(), iss, max_attempts=2)
    assert "有靜態錯誤" not in prompts[0]
    assert "有靜態錯誤" in prompts[1] and "print('RESULT a" in prompts[1]


def test_sp_jitter_spec_rejected(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    sp = [{"name": "output_jitter_rms_ps", "op": "<=", "target": 1.5, "unit": "ps"}, {"name": "cp_current_mismatch_pct", "op": "<=", "target": 2, "unit": "%"}]
    e = "\n".join(ia.validate(_issue(solver_format="sp", domain="mixed", specs=sp, acceptance={"tool": "ngspice", "testbench_sketch": "x", "metrics": [s["name"] for s in sp]}), 4))
    assert "無法量測抖動" in e


def test_theme_rotation_uses_seed_and_fuzzy_history(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    themes = ia.load_themes()["mixed"]
    names = [t["theme"] for t in themes]
    pll = next(n for n in names if "PLL" in n)
    # 舊紀錄：theme 是 LLM 改寫過的字串，標題也不同；模糊比對仍要認得它「已用過」
    hist = [{"domain": "mixed", "theme": "Type-II Charge-Pump PLL Jitter Budget Co-Optimization", "title": "Type-II charge-pump PLL jitter budget for 3.2 GHz", "date": "x"}]
    picked = [ia.pick_theme("mixed", hist)[1]["theme"]]
    assert picked[0] != pll
    # PLL 主題不再用 sv（抖動/雜訊 iverilog 量不到）
    assert next(t for t in themes if t["theme"] == pll)["fmt"] == "py"
    log = " meas tran f1 trig v(a) val=0.5 rise=2 targ v(a) val=0.5 rise=3 failed!\nError: RHS \"(f2 - f1)\" invalid\n"
    from icflow import solver_agent as S
    assert "根因" in S.ngspice_hint(log) and "f1" in S.ngspice_hint(log)


def test_timestep_too_small_hint_and_bandgap_example_present():
    from icflow import solver_agent as S, library
    h = S.ngspice_hint("doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with qn-instance q1\nrun simulation(s) aborted\n")
    assert "啟動電阻" in h and "q1" in h.lower() and "PWL" in h
    ids = [m["id"] for m in library.load_all()] if hasattr(library, "load_all") else []
    assert not ids or "analog_bandgap_banba" in ids


def test_when_out_of_interval_hint_and_corner_spread_feedback():
    from icflow import solver_agent as S
    h = S.ngspice_hint("Error: measure  tst  when(WHEN) : out of interval\n")
    assert "從未到達" in h
    rows = [{"name": "vref_tc_ppm_per_c", "op": "<=", "target": 50, "per_scenario": [12.2, 1379.7, 12.4], "worst": 1379.7, "status": "FAIL"}]
    fb = S._feedback([], [{"ok": True, "log": "", "scenario": "TT", "results": {}}], rows, None)
    assert "超過 10 倍" in fb and "corner" in fb
    from icflow import library
    t, ids = library.reference_text({"solver_format": "sp", "domain": "analog", "title": "bandgap reference", "specs": [{"name": "vref_tc_ppm_per_c"}], "theme": "bandgap", "scenario": "bandgap", "constraints": [], "acceptance": {"metrics": []}})
    assert "analog_bandgap_banba" in ids and "範例的數值限制" in t


def test_analog_sp_cycles_specs_rejected(tmp_path, monkeypatch):
    ia = _issue_mod(tmp_path, monkeypatch)
    def mk(domain, name, unit):
        sp = [{"name": name, "op": "<=", "target": 200, "unit": unit}, {"name": "vref_v", "op": "between", "target": [0.5, 0.7], "unit": "V"}]
        return _issue(solver_format="sp", domain=domain, specs=sp, acceptance={"tool": "ngspice", "testbench_sketch": "x", "metrics": [s["name"] for s in sp]})
    assert any("沒有時脈" in x for x in ia.validate(mk("analog", "startup_max_cycles", "cycles"), 4))
    assert not any("沒有時脈" in x for x in ia.validate(mk("analog", "startup_time_us", "us"), 4))
    assert not any("沒有時脈" in x for x in ia.validate(mk("mixed", "lock_cycles", "cycles"), 4))     # 混合訊號（有時脈的 DLL/ADC 等）不擋


def test_clean_log_removes_noise_keeps_errors():
    from icflow import solver_agent as S
    noise = "Note: vdd: dc value used for op instead of transient time=0 value.\nUsing SPARSE 1.3 as Direct Linear Solver\n" * 40
    log = "Error: measure  tst  when(WHEN) : out of interval\n" + noise + "RESULT a = 1\n"
    c = S.clean_log(log)
    assert "out of interval" in c and "dc value used" not in c and "RESULT a = 1" in c
    assert "從未到達" in S.ngspice_hint(c)


def test_when_expression_threshold_hint():
    from icflow import solver_agent as S
    assert "$&thr" in S.ngspice_hint("Error: measure  tst  when(WHEN) : out of interval\n")


def test_when_hint_mentions_tran_window():
    from icflow import solver_agent as S
    h = S.ngspice_hint("Error: measure  tst  when(WHEN) : out of interval\n")
    assert "視窗" in h and "規格未達" in h


def test_branch_timestep_hint_and_gmin_noise_filtered():
    from icflow import solver_agent as S
    log = ("Note: Starting dynamic gmin stepping\nWarning: Dynamic gmin stepping failed\nNote: True gmin stepping completed\n" * 5 +
           'doAnalyses: TRAN:  Timestep too small; time = 1.00312e-07, timestep = 1.25e-20: trouble with node "eamp#branch"\n')
    c = S.clean_log(log)
    assert "gmin stepping" not in c and "eamp#branch" in c
    h = S.ngspice_hint(c)
    assert "eamp#branch" in h and "echo RESULT" in h


def test_partial_results_survive_late_tran_failure(monkeypatch):
    from icflow import solver_agent as S
    log = ("RESULT vref_v = 0.6\nRESULT iq_quiescent_ua = 4.2\nRESULT startup_max_cycles = \n"
           'doAnalyses: TRAN:  Timestep too small; time = 1e-07, timestep = 1.25e-20: trouble with node "eamp#branch"\ntran simulation(s) aborted\n')
    monkeypatch.setattr(S, "sh", lambda cmd, d, t, env=None: (0, log))
    runs = S.run_scenarios({"solution.sp": "* t\n.end\n"}, "sp")
    assert all(r["ok"] and r["results"].get("iq_quiescent_ua") == 4.2 for r in runs)
    # 完全沒有任何結果時，timestep too small 仍然算失敗
    monkeypatch.setattr(S, "sh", lambda cmd, d, t, env=None: (0, "doAnalyses: TRAN:  Timestep too small; trouble with node x#branch\n"))
    assert not any(r["ok"] for r in S.run_scenarios({"solution.sp": "* t\n.end\n"}, "sp"))


def test_op_diagnose_flags_saturated_vcvs_but_not_normal_circuit():
    from icflow import solver_agent as S
    bad = "* t\nVdd vdd 0 DC 1.0\nE1 g 0 a 0 1000\nVa a 0 DC 0.6\nR1 g 0 1k\n.control\nop\nquit\n.endc\n.end\n"
    d = S.op_diagnose({"solution.sp": bad})
    assert "g=600" in d and "VCVS" in d
    ok = "* t\nVdd vdd 0 DC 1.0\nR1 vdd n 1k\nR2 n 0 1k\n.end\n"
    assert S.op_diagnose({"solution.sp": ok}) == ""


def test_literal_message_lists_lines_and_const_results():
    from icflow import solver_agent as sa
    src = 'SEED = 1\nsnr = 10\nprint(f"RESULT a = {snr}")\nx = 3.0\ny = x*2\nprint(f"RESULT b = {y}")\nprint("RESULT c = 5")\n'
    assert sa.const_results(src) == ["snr"]
    msg = sa.literal_lines(src, sa.LITERAL_RESULT)
    assert "第 7 行" in msg
    h = sa.ngspice_hint("Error: .ic: no such command available in ngspice\nmeasure vstart max(TRIG): no such vector vd")
    assert ".control" in h and "vd" in h
    h2 = sa.ngspice_hint("x.sv:3: error: Unable to assign to unresolved wires for phase_wire.")
    assert "reg" in h2


def test_validator_rejects_osc_phase_noise_sp():
    from icflow import issue_agent as ia
    import inspect
    assert "pnoise" in inspect.getsource(ia.validate)


def test_analogcoder_static_and_assemble(tmp_path):
    from icflow import analogcoder as ac
    code = ac.extract("說明\n```python\ncircuit = Circuit('x')\ncircuit.V('in','Vin',circuit.gnd,1.0)\nsimulator = circuit.simulator()\nprint(1)\n```")
    assert code.startswith("from PySpice.Unit import *") and "print(1)" not in code      # 截到 simulator 為止
    assert ac.unsafe(code) == ""
    assert "import" in ac.unsafe("import os\nx=1") and "open" in ac.unsafe("open('/etc/passwd')")
    assert ac.unsafe("x = ().__class__") != ""
    assert ac.extract("沒有程式碼") == ""
    (tmp_path / "problem_check").mkdir()
    (tmp_path / "problem_check" / "Amplifier.py").write_text("print('CHECK')\n")
    d = {"id": 1, "type": "Amplifier", "root": tmp_path}
    out = ac.assemble(d, "circuit.V('in', 'Vin', circuit.gnd, 1.5)\n")
    assert 'dc 1.5 ac 1u' in out and "CHECK" in out and "_orig = _S.NgSpiceShared.run" in out
    assert ac.run_check(d, "")["stage"] == "extract"
    assert ac.run_check(d, "import os\n")["stage"] == "static"


def test_analogcoder_report_and_cli():
    from icflow import analogcoder as ac
    res = {"total": 15, "excluded": [{"id": 11, "ok": False, "why": "x"}], "attempts": 2,
           "rows": [{"id": 1, "ok": True, "attempts": 1, "level": "Easy", "type": "Amplifier", "task": "t"},
                    {"id": 2, "ok": False, "attempts": 2, "level": "Easy", "type": "Amplifier", "task": "t2"}]}
    r = ac.report(res)
    assert "1/2" in r and "不可直接比較" in r and "p11" in r
    from icflow import cli
    assert "analogcoder" in open(cli.__file__, encoding="utf-8").read()


def test_fft_metric_feedback_mentions_coherent_sampling():
    from icflow import solver_agent as sa
    rows = [{"name": "sndr_db", "status": "FAIL", "worst": 36.2, "op": ">=", "target": 56.0, "per_scenario": [36.2]}]
    assert "相干取樣" in sa._feedback([], [], rows)


def test_cli_empty_token_vars_use_default():
    import inspect
    from icflow import cli
    src = inspect.getsource(cli)
    assert 'IC_ANALOGCODER_TOKENS") or' in src and 'IC_RTLLM_TOKENS") or' in src


def test_timeout_hint_and_ps_plausibility():
    from icflow import solver_agent as sa
    assert "縮小模擬規模" in sa.ngspice_hint("TIMEOUT after 90s")
    rows = [{"name": "output_jitter_rms_ps", "status": "PASS", "per_scenario": [228404.0]},
            {"name": "static_phase_offset_ps", "status": "PASS", "per_scenario": [0.0]},
            {"name": "output_jitter_rms_ps", "status": "PASS", "per_scenario": [2.5]}]
    out = sa.implausible(rows)
    assert out[0]["status"] == "FAIL" and out[1]["status"] == "FAIL" and out[2]["status"] == "PASS"


def test_rtllm_limit_spreads_categories():
    from icflow import rtllm
    items = [{"name": f"a{i}", "category": "A"} for i in range(5)] + [{"name": "b0", "category": "B"}, {"name": "c0", "category": "C"}]
    got = rtllm.spread(items, 3)
    assert sorted(i["category"] for i in got) == ["A", "B", "C"]


def test_rtllm_sanity_renames_mismatched_reference(tmp_path):
    import shutil
    if not shutil.which("iverilog"):
        return
    from icflow import rtllm
    d = tmp_path / "Arith" / "foo_pipe"
    d.mkdir(parents=True)
    (d / "design_description.txt").write_text("x")
    (d / "verified_bar.v").write_text("module verified_bar(input a, output y); assign y = a; endmodule\n")
    (d / "testbench.v").write_text('module tb; reg a; wire y; foo_pipe u(.a(a), .y(y)); initial begin a=1; #1; if (y==1) $display("Your Design Passed"); $finish; end endmodule\n')
    ds = rtllm.discover(tmp_path)
    assert ds and rtllm.sanity(ds)[0]["ok"]


def test_corner_invariant_and_echo_hint_and_why():
    from icflow import solver_agent as sa, analogcoder as ac
    rows = [{"name": "kick", "per_scenario": [50.0, 50.0, 49.9998]}, {"name": "ok", "per_scenario": [1.0, 2.0, 3.0]}, {"name": "z", "per_scenario": [0, 0, 0]}]
    assert sa.corner_invariant(rows) == ["kick"]
    assert "未定義的變數" in sa.ngspice_hint("echo: too many args.")
    assert "voffset" in sa._key_line("x\n meas tran voffset find v(inp) when v(outp)=0.45 cross=1 failed!\nEcho: too many args.\n")
    assert ac._why("Using SPARSE 1.3 as Direct Linear Solver\nThe circuit does not function correctly.") == "The circuit does not function correctly."
