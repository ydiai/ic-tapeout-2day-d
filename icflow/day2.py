"""Day 2：DFT → Physical Design → Sign-off → Tape-out → Silicon（驗證計畫 + 良率模型）。"""
from __future__ import annotations

import hashlib
import math
import re
import shutil
from pathlib import Path

from . import faultsim, scan_atpg, openlane_run as ol
from .common import DELIV, STATUS_ICON, WORK, Stage, cfg, guard, have, rw_json, wjson


# ------------------------------------------------------------------- 8 DFT
def dft(c) -> Stage:
    s = Stage(8, "dft", "DFT（Scan / ATPG Report）", 2)
    rtlp = WORK / "rtl" / "sar_ctrl.v"
    if rtlp.exists() and have("yosys") and have("iverilog"):
        try:
            r = scan_atpg.run(rtlp, c["design"]["name"], WORK / "scan")
        except Exception as e:          # 不讓 DFT 例外拖垮整個 Day 2；退回舊的近似法
            r = {"ok": False, "why": f"scan/ATPG 例外：{type(e).__name__}: {e}"}
        if r.get("ok"):
            ss = r["scan_sim"]
            good = (ss.get("scan_mismatches", 1) == 0 and ss.get("scan_flush_errors", 1) == 0 and ss.get("scan_patterns_applied") == r["patterns"]
                    and r["sat"] and r["aborted"] == 0 and r["test_cov"] >= 98.0)
            s.write("Scan_ATPG_Report.md", "# Scan / ATPG Report（真實 scan 插入 + SAT 確定性 ATPG + 掃描模式模擬）\n\n"
                    f"- 結論：{'✅ 通過' if good else '❌ 未達標'}（判準：scan 模擬 0 mismatch、flush test 0 錯、SAT 無 aborted、test coverage ≥ 98%）\n\n"
                    "## 1. Scan 插入\n"
                    f"- 在合成後的通用閘級 netlist 上，對每個 flip-flop 的 D 前加 2:1 MUX（`scan_en` 選 `scan_in`/前一級 Q），串成 **1 條 scan chain，長度 {r['chain']}**\n"
                    "- 新增埠：`scan_en`、`scan_in`、`scan_out`；輸出 `" + c["design"]["name"] + "_scan.v`\n\n"
                    "## 2. ATPG（全掃描、net 層級 stuck-at）\n"
                    f"- 故障總數 {r['faults']}；偵測 {r['detected']}；不可測（SAT 證明冗餘）{r['untestable']}；中止 {r['aborted']}\n"
                    f"- **Fault coverage {r['fault_cov']}%｜Test coverage {r['test_cov']}%**（Test coverage ＝ 偵測 /（總數 − 不可測））\n"
                    f"- 圖樣：64 筆隨機（先刪掉容易的故障，純隨機覆蓋 {r['rand_cov']}%）+ {r['sat_patterns']} 筆 SAT 確定性圖樣 ＝ {r['patterns']} 筆；可控制輸入 {r['pis']} 個 PI + {r['chain']} 個 flop\n"
                    f"- 估計掃描測試週期 ≈ {(r['patterns'] + 1) * (r['chain'] + 1) + r['chain']}（(P+1)(L+1)+L）\n"
                    + (("- 不可測故障：" + "、".join(r["untestable_list"]) + "\n") if r["untestable_list"] else "") +
                    "\n## 3. 掃描模式模擬（iverilog，對**插入 scan 之後**的 netlist）\n"
                    f"- Flush test（交替圖樣 shift 2L 週期，scan_out 須為 scan_in 延遲 L 週期）：錯誤 {ss.get('scan_flush_errors')}\n"
                    f"- 逐一施加 {ss.get('scan_patterns_applied')} 個圖樣（shift-in → 施加 PI 量 PO → capture → shift-out 比對）：mismatch **{ss.get('scan_mismatches')}**\n\n"
                    "## 範圍與限制（務必閱讀）\n"
                    "- 用的是 Yosys 通用閘庫與一般 DFF + MUX，**不是 sky130 scan flop（sdfxtp）**；OpenLane 版圖（stage 9~11）使用的是**無 scan 版本**\n"
                    "- net（stem）層級 stuck-at；沒有 branch fault、transition/at-speed、IDDQ、scan compression、BIST\n"
                    "- 假設 reset 於測試時為非作用、clk 不進組合邏輯；時脈域/多 chain/lock-up latch 不在範圍\n"
                    "- SAT 為完備演算法：UNSAT 即真的不可測，因此 test coverage 的分母是證明過的\n")
            for f in (WORK / "scan" / f"{c['design']['name']}_scan.v", WORK / "scan" / "scan_tb.sv", WORK / "scan" / "atpg_patterns.txt"):
                s.copy(f)
            s.metrics = {k: r[k] for k in ("faults", "detected", "untestable", "fault_cov", "test_cov", "patterns", "chain")} | {"scan_mismatches": r["scan_sim"].get("scan_mismatches")}
            return s.finish("PASS" if good else ("PARTIAL" if not r["sat"] else "FAIL"),
                            f"scan chain {r['chain']} flop；ATPG test coverage {r['test_cov']}%（{r['patterns']} 圖樣）；掃描模式模擬 mismatch {r['scan_sim'].get('scan_mismatches')}"
                            "；（通用閘級，版圖為無 scan 版）", "Yosys + PySAT + iverilog")
        why = r.get("why", "")
    else:
        why = "沒有 Day 1 的 RTL 或缺 yosys/iverilog"
    nl = WORK / "netlist.json"
    if not nl.exists():
        return s.finish("SKIPPED", f"{why}；也沒有閘級 netlist（先跑 Day 1）", "—")
    r = faultsim.analyze(nl, c["design"]["name"])
    s.write("Scan_ATPG_Report.md", "# Scan / ATPG Report（退回近似：隨機圖樣 stuck-at 故障模擬）\n\n"
            f"> 真實 scan/ATPG 未能執行：{why}\n> 以下為全掃描假設的隨機圖樣近似，沒有 scan 插入、沒有 deterministic ATPG。\n\n"
            f"- 故障總數：{r['faults']}；偵測：{r['detected']}；覆蓋率 {r['coverage_pct']}%；flip-flop：{r['flops']}\n")
    s.metrics = {k: r[k] for k in ("faults", "detected", "coverage_pct", "flops")}
    return s.finish("PARTIAL", f"退回近似：隨機圖樣覆蓋 {r['coverage_pct']}%（{why}）", "faultsim（自製）")


# --------------------------------------------------------- 9 physical design
INTEREST = r"(instance__count|die__area|core__area|utilization|wirelength|timing__(setup|hold)__ws|power__total|drc|lvs|antenna|ir__|xor|slew|cap|fanout)"


def physical(c, mock: bool) -> tuple[Stage, Path | None]:
    s = Stage(9, "physical_design", "Physical Design（Floorplan、P&R Report）", 2)
    rtl = WORK / "rtl" / "sar_ctrl.v"
    cmd = "" if mock else ol.available()
    if not cmd:
        s.write("README.md", "# Physical Design 略過\n\n找不到 OpenLane 2（需 `pip install openlane` 且有 docker，或已安裝 OpenROAD/Yosys/Magic/Netgen）。\n"
                "在 GitHub Actions 上會自動安裝；本機請見 README。")
        return s.finish("SKIPPED", "沒有 OpenLane（mock 或工具缺失）；不產生任何假的 layout 結果", "—"), None
    d = ol.prepare(rtl, c)
    res = ol.run(d, cmd)
    rd = ol.run_dir(d)
    s.write("openlane_log_tail.txt", res["log"][-6000:])
    if rd is None or not ol.flat_metrics(rd):
        return s.finish("FAIL", f"OpenLane 未產生 metrics（rc={res['rc']}）；見 openlane_log_tail.txt", "OpenLane"), rd
    m = ol.flat_metrics(rd)
    wjson(DELIV / "09_physical_design" / "metrics.json", m)
    s.docs.append("metrics.json")
    fp = ol.find_reports(rd, *ol.STEP_KEYS["floorplan"])
    pnr = ol.find_reports(rd, *ol.STEP_KEYS["pnr"], limit=10)
    for i, p in enumerate(fp):
        shutil.copy(p, s.dir / f"floorplan_{i}_{p.name}"); s.docs.append(f"floorplan_{i}_{p.name}")
    for i, p in enumerate(pnr):
        shutil.copy(p, s.dir / f"pnr_{i}_{p.name}"); s.docs.append(f"pnr_{i}_{p.name}")
    rows = "\n".join(f"| `{k}` | {v} |" for k, v in sorted(ol.keys(m, INTEREST).items()))
    s.write("Floorplan_PnR_Report.md", "# Floorplan / P&R Report（OpenLane 2 Classic flow，sky130A）\n\n"
            f"- 設計：{c['design']['name']}，clock {c['design']['clock_period_ns']} ns，FP_CORE_UTIL=35\n- run：`runs/{ol.RUN_TAG}`\n\n"
            f"## 關鍵 metrics（節錄自 final/metrics.json；完整檔已附）\n| key | value |\n|---|---|\n{rows}\n\n"
            "## 附帶的原始報告\n" + "\n".join(f"- `{n}`" for n in s.docs if n.startswith(("floorplan_", "pnr_"))))
    s.metrics = {"has_metrics": True}
    return s.finish("PASS", f"OpenLane 完成；instance={m.get('design__instance__count', '?')}", "OpenLane 2"), rd


# ------------------------------------------------------------------ 10 signoff
def checks(m: dict, vdd: float) -> list[dict]:
    """全部由 metrics 數字判定；key 不存在 → UNKNOWN，不是 PASS。"""
    rows = []

    def worst(pattern, fn=min):
        ks = ol.keys(m, pattern)
        return (fn(ks.values()), len(ks)) if ks else (None, 0)

    for name, pat in (("setup WNS ≥ 0 (ns)", r"^timing__setup__ws"), ("hold WNS ≥ 0 (ns)", r"^timing__hold__ws")):
        v, n = worst(pat)
        rows.append({"item": name, "value": v, "detail": f"{n} 個 corner", "status": "UNKNOWN" if v is None else ("PASS" if v >= 0 else "FAIL")})
    for name, pat in (("DRC (Magic) = 0", r"^magic__drc_error__count"), ("DRC (KLayout) = 0", r"^klayout__drc_error__count"),
                      ("Route DRC = 0", r"^route__drc_errors$")):
        v, n = worst(pat, max)
        rows.append({"item": name, "value": v, "detail": "", "status": "N/A" if v is None else ("PASS" if v == 0 else "FAIL")})
    v, _ = worst(r"^design__lvs_error__count", max)
    rows.append({"item": "LVS errors = 0", "value": v, "detail": "", "status": "UNKNOWN" if v is None else ("PASS" if v == 0 else "FAIL")})
    v, _ = worst(r"^design__xor_difference__count", max)
    rows.append({"item": "GDS vs DEF XOR = 0", "value": v, "detail": "", "status": "N/A" if v is None else ("PASS" if v == 0 else "FAIL")})
    v, _ = worst(r"^ir__voltage__worst")
    if v is None:
        rows.append({"item": "IR drop < 5% VDD", "value": None, "detail": "", "status": "UNKNOWN"})
    else:
        drop = (vdd - v) / vdd * 100
        rows.append({"item": "IR drop < 5% VDD", "value": round(drop, 3), "detail": f"worst V={v}", "status": "PASS" if drop < 5 else "FAIL"})
    rows.append({"item": "EM 分析", "value": None, "detail": "OpenLane 無 EM sign-off", "status": "N/A"})
    return rows


def signoff(c, rd: Path | None) -> Stage:
    s = Stage(10, "signoff", "Sign-off（STA、DRC、LVS、IR/EM Report）", 2)
    if rd is None:
        return s.finish("SKIPPED", "沒有 OpenLane run", "—")
    m = ol.flat_metrics(rd)
    rows = checks(m, c["design"]["vdd"])
    for fname, subs in (("STA", ol.STEP_KEYS["STA"]), ("DRC", ol.STEP_KEYS["DRC"]), ("LVS", ol.STEP_KEYS["LVS"]), ("IR", ol.STEP_KEYS["IR"])):
        for i, p in enumerate(ol.find_reports(rd, *subs, limit=3)):
            shutil.copy(p, s.dir / f"{fname}_{i}_{p.name}"); s.docs.append(f"{fname}_{i}_{p.name}")
    s.write("Signoff_Report.md", "# Sign-off Report（STA / DRC / LVS / IR / EM）\n\n"
            "| 項目 | 數值 | 說明 | 判定 |\n|---|---|---|---|\n" +
            "\n".join(f"| {r['item']} | {r['value'] if r['value'] is not None else '—'} | {r['detail']} | {STATUS_ICON.get(r['status'], '')} {r['status']} |" for r in rows) +
            "\n\n> 判定只看 OpenLane `final/metrics.json` 的數字；key 不存在 → UNKNOWN（不算 PASS）。原始報告已附在同資料夾。\n"
            "> ⚠️ 限制：IR drop 未提供電源腳位置（VSRC_LOC_FILES），數值僅供參考；時序使用 OpenLane 的通用 SDC；未做等價性檢查（EQY）。\n\n"
            "## 相關 metrics\n```\n" + "\n".join(f"{k} = {v}" for k, v in sorted(ol.keys(m, r'(timing__|drc|lvs|ir__|antenna|xor)').items())) + "\n```")
    wjson(WORK / "signoff_rows.json", rows)
    bad = [r for r in rows if r["status"] == "FAIL"]
    unk = [r for r in rows if r["status"] == "UNKNOWN"]
    st = "FAIL" if bad else ("PARTIAL" if unk else "PASS")
    return s.finish(st, f"{sum(r['status'] == 'PASS' for r in rows)} PASS / {len(bad)} FAIL / {len(unk)} UNKNOWN", "OpenLane(OpenSTA/Magic/Netgen/OpenROAD)")


# ------------------------------------------------------------------ 11 tape-out
def tapeout(c, rd: Path | None) -> tuple[Stage, Path | None]:
    s = Stage(11, "tapeout", "Tape-out（GDSII、Tape-out Checklist）", 2)
    gds = ol.gds_files(rd)[0] if rd and ol.gds_files(rd) else None
    if gds:
        shutil.copy(gds, s.dir / f"{c['design']['name']}.gds"); s.docs.append(f"{c['design']['name']}.gds")
    rows = rw_json(WORK / "signoff_rows.json", []) or []
    meta = rw_json(WORK / "rtl_meta.json", {}) or {}
    st1 = {r["item"]: r["status"] for r in rows}
    items = [("GDSII 檔案存在且非空", "PASS" if gds and gds.stat().st_size > 0 else "FAIL"),
             ("RTL 黃金 TB 0 mismatch", "PASS" if (meta.get("golden") or {}).get("mismatches") == 0 else "FAIL"),
             ("RTL 為 LLM 撰寫版本（非 fallback）", "PASS" if not meta.get("used_reference_rtl") else "N/A（使用參考 RTL）")]
    items += [(r["item"], r["status"]) for r in rows]
    bad = [i for i, st in items if st == "FAIL"]
    unk = [i for i, st in items if st == "UNKNOWN"]
    s.write("Tape-out_Checklist.md", "# Tape-out Checklist（由程式依報告填寫）\n\n| 項目 | 狀態 |\n|---|---|\n" +
            "\n".join(f"| {i} | {STATUS_ICON.get(st.split('（')[0], '')} {st} |" for i, st in items) +
            "\n\n> **這是開源 sky130 的展示流程，不是任何晶圓廠的正式 tape-out**：未做 foundry DRC deck 完整簽核、沒有 seal ring/IO pad/MPW 整合、沒有保證金/NDA。")
    if gds:
        wh = ol.gds_bbox_um(gds)
        s.metrics = {"gds_bytes": gds.stat().st_size, "bbox_um": wh}
    if not gds:
        return s.finish("SKIPPED" if rd is None else "FAIL", "沒有 GDSII", "—"), None
    pkg = _package(c, s, rd, rows, meta)
    return s.finish("FAIL" if bad else ("PARTIAL" if unk else "PASS"),
                    f"GDSII {gds.stat().st_size / 1024:.0f} KB；checklist FAIL={len(bad)} UNKNOWN={len(unk)}；交付包 {len(pkg)} 個檔案", "OpenLane + 程式 checklist"), gds


def _package(c, s: Stage, rd: Path, rows: list, meta: dict) -> list[dict]:
    """交付包：GDS/LEF/LIB/DEF/SPEF/SDF/netlist/SDC + RTL + rtl.f + MANIFEST + Release Note。內容全部來自實際檔案或程式判定。"""
    pk = s.dir / "package"
    shutil.rmtree(pk, ignore_errors=True)
    files = ol.collect_package(rd, pk)
    rtl = WORK / "rtl" / f"{c['design']['name']}.v"
    if rtl.exists():
        (pk / "rtl").mkdir(parents=True, exist_ok=True)
        shutil.copy(rtl, pk / "rtl" / rtl.name)
        (pk / "rtl" / "rtl.f").write_text(f"{rtl.name}\n", encoding="utf-8")
        files.append({"path": f"rtl/{rtl.name}", "bytes": rtl.stat().st_size, "sha256": hashlib.sha256(rtl.read_bytes()).hexdigest()})
        files.append({"path": "rtl/rtl.f", "bytes": (pk / "rtl" / "rtl.f").stat().st_size, "sha256": hashlib.sha256((pk / "rtl" / "rtl.f").read_bytes()).hexdigest()})
    kinds = sorted({f["path"].split("/")[0] for f in files})
    man = ["# MANIFEST（交付包檔案清單）", "", f"- 設計：{c['design']['name']}（{c['design']['title']}），PDK {c['design']['pdk']}", f"- 檔案數：{len(files)}；類別：{', '.join(kinds) or '無'}", "",
           "| 檔案 | bytes | sha256 |", "|---|---|---|"] + [f"| `{f['path']}` | {f['bytes']} | `{f['sha256'][:16]}…` |" for f in files]
    (pk / "MANIFEST.md").write_text("\n".join(man) + "\n", encoding="utf-8")
    stages = {st["num"]: st for st in __import__("icflow.common", fromlist=["load_stages"]).load_stages()}
    stat = lambda n: f"{stages[n]['status']}" if n in stages else "未知"
    rn = ["# Release Note", "", f"- 設計：{c['design']['title']}（`{c['design']['name']}`）", f"- 目標：{c['design']['pdk']}，clock {c['design']['clock_period_ns']} ns，VDD {c['design']['vdd']} V",
          "- 版本：v0.1（展示流程產出；非晶圓廠正式 tape-out）", "", "## Sign-off 摘要（工具判定）", "| 項目 | 數值 | 判定 |", "|---|---|---|"]
    rn += [f"| {r['item']} | {r['value'] if r['value'] is not None else '—'} | {r['status']} |" for r in rows]
    rn += ["", "## 各階段狀態", *(f"- 階段 {n}：{stat(n)}" for n in range(1, 11)),
           "", "## 已知限制（交付前必讀）",
           f"- RTL：{'使用參考 RTL（LLM 版本未通過黃金 TB）' if meta.get('used_reference_rtl') else 'LLM 撰寫版本，已通過黃金 TB'}",
           "- DFT：僅隨機圖樣故障模擬，沒有真正的 scan 插入與 ATPG pattern，無 ATE 測試檔",
           "- 時序約束：使用 OpenLane 通用 SDC，非客製約束；IR drop 未提供電源腳位置，僅供參考；未做等價性檢查",
           "- 未包含：Datasheet、封裝與 bonding 資料、foundry tape-out 表單、seal ring/IO pad、MPW 整合",
           "- Silicon 階段只有驗證計畫與假設 D0 的良率模型，沒有任何實測資料"]
    (pk / "Release_Note.md").write_text("\n".join(rn) + "\n", encoding="utf-8")
    for n in ("package/MANIFEST.md", "package/Release_Note.md", "package/rtl/rtl.f"):
        if (s.dir / n).exists() and n not in s.docs:
            s.docs.append(n)
    return files


# ---------------------------------------------------------------- 12 silicon
def murphy(area_cm2: float, d0: float) -> float:
    x = area_cm2 * d0
    return 1.0 if x == 0 else ((1 - math.exp(-x)) / x) ** 2


def silicon(c, gds: Path | None) -> Stage:
    s = Stage(12, "silicon", "Silicon（Validation Report、Yield Report）", 2)
    meta = rw_json(WORK / "rtl_meta.json", {}) or {}
    g = meta.get("golden") or {}
    s.write("Validation_Report.md", "# Validation Report（無實體晶片 → 驗證計畫 + 前矽證據）\n\n"
            "> **沒有晶片，所以沒有任何實測資料。** 下表「量測」欄全為 N/A；「前矽證據」來自本專案的實際模擬/報告。\n\n"
            "| Test | 方法（上板） | 前矽證據 | 量測 |\n|---|---|---|---|\n"
            f"| Reset / idle | 上電 + rst_n 序列，量 busy | 黃金 TB 中途 reset 測試 PASS={g.get('mismatches') == 0} | N/A |\n"
            f"| 256 碼掃描 | 以 DAC 掃描輸入 + 邏輯分析儀擷取 result | 黃金 TB codes_tested={g.get('codes_tested')}，mismatches={g.get('mismatches')} | N/A |\n"
            f"| 轉換延遲 | 量 start→done | 模擬 {g.get('latency_cycles')} cycles（規格 ≤20） | N/A |\n"
            f"| 時脈頻率 | 掃 clock 至 fail 點（Shmoo） | STA WNS 見 Sign-off | N/A |\n"
            "| 溫度/電壓 | -40~125C、VDD ±10% | 僅 STA 多 corner | N/A |\n")
    wh = ol.gds_bbox_um(gds) if gds else None
    if not wh:
        s.write("Yield_Report.md", "# Yield Report\n\n沒有 GDSII，無法由面積估算良率。")
        return s.finish("PLAN", "驗證計畫已產出；無 GDS，良率模型略過", "—")
    a_cm2 = wh[0] * wh[1] * 1e-8
    wafer = c["yield_model"]["wafer_mm"]
    dies = int(math.pi * (wafer / 2) ** 2 / (wh[0] * wh[1] * 1e-6) - math.pi * wafer / math.sqrt(2 * wh[0] * wh[1] * 1e-6))
    rows = [(d0, murphy(a_cm2, d0)) for d0 in c["yield_model"]["d0_per_cm2"]]
    s.write("Yield_Report.md", "# Yield Report（🧮 模型，非實測）\n\n"
            f"- 晶粒尺寸（GDS bbox）：{wh[0]:.1f} × {wh[1]:.1f} µm = {a_cm2:.2e} cm²（**不含 seal ring / pad**）\n- {wafer} mm 晶圓粗估晶粒數：{dies}\n"
            "- 模型：Murphy，Y = ((1−e^(−A·D0))/(A·D0))²；**D0 為假設值**（本專案沒有任何製程缺陷資料）\n\n"
            "| D0 (/cm²) | 預估良率 | 每片良品 |\n|---|---|---|\n" + "\n".join(f"| {d} | {y * 100:.2f}% | {int(dies * y)} |" for d, y in rows) +
            "\n\n> 對這麼小的晶粒，良率主要由 D0 假設決定，結論參考價值有限；真實良率需 wafer sort / final test 資料。")
    s.metrics = {"die_um": wh, "yield_pct_d0_0.1": round(rows[1][1] * 100, 2)}
    return s.finish("MODEL", "驗證計畫（無實測）+ Murphy 良率模型（假設 D0）", "模型")


def run(mock: bool) -> list[Stage]:
    c = cfg()
    out = [guard(8, "dft", "DFT", 2, dft, c)]
    r = guard(9, "physical_design", "Physical Design", 2, physical, c, mock)
    pd, rd = r if isinstance(r, tuple) else (r, None)
    out.append(pd)
    out.append(guard(10, "signoff", "Sign-off", 2, signoff, c, rd))
    r = guard(11, "tapeout", "Tape-out", 2, tapeout, c, rd)
    to, gds = r if isinstance(r, tuple) else (r, None)
    out.append(to)
    out.append(guard(12, "silicon", "Silicon", 2, silicon, c, gds))
    # 把 sky130 合成報告補進 07
    if rd:
        d7 = DELIV / "07_synthesis"
        for i, p in enumerate(ol.find_reports(rd, "yosys", "synthesis", limit=3)):
            if d7.exists():
                shutil.copy(p, d7 / f"sky130_{i}_{p.name}")
    return out
