"""真實的 scan 插入 + 確定性 ATPG（SAT）+ 掃描模式模擬驗證。

流程（全部依實際 netlist 計算，不是估計）：
 1. Yosys 重新合成成「只含 AND/OR/…/MUX 與帶非同步 reset 的 DFF」的通用閘級 JSON（`dfflegalize`）。
 2. 掃描插入：每個 flop 的 D 前加一個 2:1 MUX（SE 選 SI），串成單一 scan chain，新增 scan_en/scan_in/scan_out 埠。
 3. 全掃描組合 ATPG：PI + flop Q 為可控制點，PO + flop D 為可觀測點；先用隨機圖樣刪掉容易的故障，
    剩下的用 SAT（miter）逐一求圖樣；UNSAT ＝ 證明為不可測（冗餘）故障。
 4. 掃描模式模擬：用 iverilog 對「插入 scan 後的 netlist」跑 flush test 與每一個 ATPG 圖樣
    （shift-in → 施加 PI 量 PO → capture → shift-out 比對），確認 scan chain 與圖樣在實際 netlist 上成立。
限制：通用閘庫（不是 sky130 scan flop）、net（stem）層級 stuck-at、無 transition/at-speed、無 compression；
OpenLane 版圖用的是無 scan 版本。
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from .common import have, sh

GATE = {"$_AND_", "$_NAND_", "$_OR_", "$_NOR_", "$_XOR_", "$_XNOR_", "$_ANDNOT_", "$_ORNOT_", "$_NOT_", "$_BUF_", "$_MUX_"}
ABC = "AND,NAND,OR,NOR,XOR,XNOR,ANDNOT,ORNOT,MUX"
DFFS = "-cell $_DFF_P_ 01 -cell $_DFF_PN0_ 01 -cell $_DFF_PN1_ 01 -cell $_DFF_PP0_ 01 -cell $_DFF_PP1_ 01"


def _b(v):
    return v if isinstance(v, list) else [v]


def synth_json(rtl: Path, top: str, out: Path) -> tuple[bool, str]:
    rc, log = sh(["yosys", "-q", "-p", f"read_verilog {rtl}; synth -top {top} -flatten; dfflegalize {DFFS}; abc -g {ABC}; opt_clean; write_json {out.name}"], out.parent, 300)
    return rc == 0 and out.exists(), log


# ------------------------------------------------------------------ scan insertion
def insert_scan(src_json: Path, top: str, dst_json: Path) -> dict:
    data = json.loads(src_json.read_text(encoding="utf-8"))
    mod = data["modules"][top]
    ids = [b for p in mod["ports"].values() for b in p["bits"] if isinstance(b, int)]
    for c in mod["cells"].values():
        for v in c["connections"].values():
            ids += [b for b in _b(v) if isinstance(b, int)]
    nid = max(ids) + 1
    for nm in ("scan_en", "scan_in", "scan_out"):
        if nm in mod["ports"]:
            raise ValueError(f"埠名 {nm} 已存在")
    se, si0 = nid, nid + 1
    nid += 2
    flops = sorted((k for k, c in mod["cells"].items() if c["type"].startswith("$_DFF")), key=lambda k: k)
    if not flops:
        raise ValueError("沒有 flip-flop，無法插入 scan")
    prev, order = si0, []
    for i, k in enumerate(flops):
        c = mod["cells"][k]
        d, q = _b(c["connections"]["D"])[0], _b(c["connections"]["Q"])[0]
        mod["cells"][f"scan_mux_{i}"] = {"hide_name": 0, "type": "$_MUX_", "parameters": {}, "attributes": {},
                                        "port_directions": {"A": "input", "B": "input", "S": "input", "Y": "output"},
                                        "connections": {"A": [d], "B": [prev], "S": [se], "Y": [nid]}}
        c["connections"]["D"] = [nid]
        nid += 1
        prev = q
        order.append({"index": i, "cell": k, "q": q, "d": d, "type": c["type"], "r": (_b(c["connections"].get("R", [None]))[0])})
    mod["ports"]["scan_en"] = {"direction": "input", "bits": [se]}
    mod["ports"]["scan_in"] = {"direction": "input", "bits": [si0]}
    mod["ports"]["scan_out"] = {"direction": "output", "bits": [prev]}
    for nm, b in (("scan_en", se), ("scan_in", si0), ("scan_out", prev)):
        mod["netnames"].setdefault(nm, {"hide_name": 0, "bits": [b], "attributes": {}})
    dst_json.write_text(json.dumps(data), encoding="utf-8")
    return {"flops": order, "scan_en": se, "scan_in": si0, "scan_out": prev}


# ------------------------------------------------------------------ 組合模型
class Model:
    def __init__(self, json_path: Path, top: str, scanned: bool = False):
        mod = json.loads(json_path.read_text(encoding="utf-8"))["modules"][top]
        self.mod = mod
        self.pi, self.po = [], []             # [(port, bit_idx, net)]
        for nm, p in mod["ports"].items():
            for i, b in enumerate(p["bits"]):
                if isinstance(b, int):
                    (self.pi if p["direction"] == "input" else self.po).append((nm, i, b))
        self.gates, self.flops = [], []
        for k, c in mod["cells"].items():
            t, cn = c["type"], c["connections"]
            if t.startswith("$_DFF"):
                self.flops.append((k, c))
            elif t in GATE:
                if t == "$_MUX_":
                    ins = (_b(cn["A"])[0], _b(cn["B"])[0], _b(cn["S"])[0])
                elif t in ("$_NOT_", "$_BUF_"):
                    ins = (_b(cn["A"])[0],)
                else:
                    ins = (_b(cn["A"])[0], _b(cn["B"])[0])
                self.gates.append((t, ins, _b(cn["Y"])[0]))
            else:
                raise ValueError(f"不支援的 cell {t}")
        self.clk = {_b(c["connections"]["C"])[0] for _, c in self.flops}
        self.rst = {}                         # net -> 非作用電位
        for _, c in self.flops:
            if "R" in c["connections"]:
                r = _b(c["connections"]["R"])[0]
                if isinstance(r, int):
                    self.rst[r] = 0 if c["type"].split("_")[2][1] == "P" else 1
        self.qs = [(k, _b(c["connections"]["Q"])[0], _b(c["connections"]["D"])[0]) for k, c in self.flops]
        self.rnets = set(self.rst)
        if scanned:                       # 功能模式：scan_en=0（MUX 選 D）
            self.rst[mod["ports"]["scan_en"]["bits"][0]] = 0
            self.rst[mod["ports"]["scan_in"]["bits"][0]] = 0
        skip = self.clk | set(self.rst)
        sc = {self.mod["ports"][p]["bits"][0] for p in ("scan_en", "scan_in") if p in self.mod["ports"]} if scanned else set()
        self.free_pi = [n for _, _, n in self.pi if n not in skip and n not in sc]
        self.free = self.free_pi + [q for _, q, _ in self.qs]
        self.obs = sorted({n for _, _, n in self.po if isinstance(n, int)} - ({_b(mod["ports"]["scan_out"]["bits"])[0]} if scanned else set())
                          | {d for _, _, d in self.qs if isinstance(d, int)})
        avail = set(self.free) | set(self.rst) | self.clk
        order, pend = [], list(self.gates)
        while pend:
            nxt = []
            for g in pend:
                if all((not isinstance(i, int)) or i in avail for i in g[1]):
                    order.append(g); avail.add(g[2])
                else:
                    nxt.append(g)
            if len(nxt) == len(pend):
                raise ValueError("組合迴圈或未驅動的輸入")
            pend = nxt
        self.order = order
        used = set(self.obs)
        for _, ins, _ in order:
            used.update(i for i in ins if isinstance(i, int))
        self.nets = sorted(((set(self.free) | {g[2] for g in order}) & used) - set(self.rst) - self.clk)

    def sim(self, vals: dict, M: int, fault=None) -> dict:
        v = dict(vals)
        for r, inact in self.rst.items():
            v[r] = M if inact else 0
        if fault and fault[0] in v and fault[0] in self.free:
            v[fault[0]] = M if fault[1] else 0

        def g(x):
            return (M if x == "1" else 0) if not isinstance(x, int) else v[x]
        for t, ins, y in self.order:
            a = [g(x) for x in ins]
            if t == "$_AND_": r = a[0] & a[1]
            elif t == "$_NAND_": r = ~(a[0] & a[1]) & M
            elif t == "$_OR_": r = a[0] | a[1]
            elif t == "$_NOR_": r = ~(a[0] | a[1]) & M
            elif t == "$_XOR_": r = a[0] ^ a[1]
            elif t == "$_XNOR_": r = ~(a[0] ^ a[1]) & M
            elif t == "$_ANDNOT_": r = a[0] & (~a[1] & M)
            elif t == "$_ORNOT_": r = a[0] | (~a[1] & M)
            elif t == "$_NOT_": r = ~a[0] & M
            elif t == "$_BUF_": r = a[0]
            else: r = (a[0] & ~a[2] & M) | (a[1] & a[2])
            if fault and fault[0] == y:
                r = M if fault[1] else 0
            v[y] = r
        return v


# ------------------------------------------------------------------ SAT ATPG
def _sat():
    try:
        from pysat.solvers import Glucose3
        return Glucose3
    except Exception:
        return None


def atpg(m: Model, n_rand: int = 64, seed: int = 1) -> dict:
    Solver = _sat()
    rng = random.Random(seed)
    faults = [(n, s) for n in m.nets for s in (0, 1)]
    M = (1 << n_rand) - 1
    base = {n: rng.getrandbits(n_rand) for n in m.free}
    good = m.sim(base, M)
    det = {}
    for f in faults:
        fv = m.sim(base, M, f)
        if any(fv[o] ^ good[o] for o in m.obs):
            det[f] = "random"
    rand_cov = round(100.0 * len(det) / len(faults), 2) if faults else 100.0
    patterns = []          # [{net: 0/1}]
    untestable, aborted = [], []
    if Solver is None:
        return {"faults": faults, "det": det, "untestable": [], "aborted": [f for f in faults if f not in det], "patterns": [], "rand_cov": rand_cov, "sat": False}
    # 好電路 CNF
    var = {}

    def V(n):
        if n not in var:
            var[n] = len(var) + 2
        return var[n]
    TRUE = 1

    def L(x, tbl):
        if not isinstance(x, int):
            return TRUE if x == "1" else -TRUE
        if x in m.rst:
            return TRUE if m.rst[x] else -TRUE
        return tbl(x)

    def enc(t, ins, y, tbl_in, yv):
        a = [L(x, tbl_in) for x in ins]
        cl = []
        if t in ("$_AND_", "$_NAND_"):
            o = yv if t == "$_AND_" else -yv
            cl = [[-o, a[0]], [-o, a[1]], [o, -a[0], -a[1]]]
        elif t in ("$_OR_", "$_NOR_"):
            o = yv if t == "$_OR_" else -yv
            cl = [[o, -a[0]], [o, -a[1]], [-o, a[0], a[1]]]
        elif t in ("$_XOR_", "$_XNOR_"):
            o = yv if t == "$_XOR_" else -yv
            cl = [[-o, a[0], a[1]], [-o, -a[0], -a[1]], [o, -a[0], a[1]], [o, a[0], -a[1]]]
        elif t == "$_ANDNOT_":
            cl = [[-yv, a[0]], [-yv, -a[1]], [yv, -a[0], a[1]]]
        elif t == "$_ORNOT_":
            cl = [[yv, -a[0]], [yv, a[1]], [-yv, a[0], -a[1]]]
        elif t == "$_NOT_":
            cl = [[yv, a[0]], [-yv, -a[0]]]
        elif t == "$_BUF_":
            cl = [[yv, -a[0]], [-yv, a[0]]]
        else:
            A, B, S = a
            cl = [[S, -A, yv], [S, A, -yv], [-S, -B, yv], [-S, B, -yv]]
        return cl
    for n in m.free:
        V(n)
    for _, ins, y in m.order:
        V(y)
    gcl = [[TRUE]]
    for t, ins, y in m.order:
        gcl += enc(t, ins, y, V, V(y))
    fanout = {}
    for t, ins, y in m.order:
        for i in ins:
            if isinstance(i, int):
                fanout.setdefault(i, []).append(y)
    for f in faults:
        if f in det:
            continue
        net, sv = f
        cone, st = {net}, [net]
        while st:
            x = st.pop()
            for y in fanout.get(x, []):
                if y not in cone:
                    cone.add(y); st.append(y)
        obs_in = [o for o in m.obs if o in cone]
        if not obs_in:
            untestable.append(f); continue
        fv = {}
        nxt = [len(var) + 2]

        def FV(x):
            if x not in cone:
                return V(x)
            if x not in fv:
                fv[x] = nxt[0]; nxt[0] += 1
            return fv[x]
        cl = [c[:] for c in gcl]
        cl.append([FV(net)] if sv else [-FV(net)])
        for t, ins, y in m.order:
            if y in cone and y != net:
                cl += enc(t, ins, y, FV, FV(y))
        dv = []
        for o in obs_in:
            d = nxt[0]; nxt[0] += 1
            a, b = V(o), FV(o)
            cl += [[-d, a, b], [-d, -a, -b], [d, -a, b], [d, a, -b]]
            dv.append(d)
        cl.append(dv)
        s = Solver(bootstrap_with=cl)
        ok = s.solve()
        model = set(x for x in (s.get_model() or []) if x > 0)
        s.delete()
        if not ok:
            untestable.append(f); continue
        pat = {n: 1 if V(n) in model else 0 for n in m.free}
        patterns.append(pat)
        pv = m.sim(pat, 1)
        for g2 in faults:
            if g2 in det or g2 in untestable:
                continue
            fv2 = m.sim(pat, 1, g2)
            if any(fv2[o] ^ pv[o] for o in m.obs):
                det[g2] = "sat"
    return {"faults": faults, "det": det, "untestable": untestable, "aborted": [], "patterns": patterns, "rand_cov": rand_cov, "sat": True,
            "rand_patterns": [{n: (base[n] >> i) & 1 for n in m.free} for i in range(n_rand)]}


# ------------------------------------------------------------------ 掃描模式 testbench
def build_tb(m: Model, chain: dict, pats: list[dict], top: str) -> str:
    flops = chain["flops"]
    L = len(flops)
    ports = m.mod["ports"]
    ctl = {"clk": next(iter(m.clk))} if m.clk else {}
    pis = [(p, i, n) for p, i, n in m.pi if n in set(m.free_pi)]
    pos = [(p, i, n) for p, i, n in m.po if p != "scan_out" and isinstance(n, int)]
    clk_port = next(p for p, d in ports.items() if d["bits"] == [next(iter(m.clk))])
    rst_ports = {}
    for p, d in ports.items():
        for b in d["bits"]:
            if b in m.rnets:
                rst_ports[p] = m.rst[b]
    out = ["`timescale 1ns/1ps", "module scan_tb;"]
    for p, d in ports.items():
        w = len(d["bits"])
        rng = f"[{w - 1}:0] " if w > 1 else ""
        out.append(f"  {'wire' if d['direction'] == 'output' else 'reg'} {rng}{p};")
    conn = ", ".join(f".{p}({p})" for p in ports)
    out += [f"  {top} dut({conn});", "  integer errs = 0, flush_errs = 0, k, i, npat = 0;",
            f"  reg [{L - 1}:0] st, cap; reg [{max(len(pis), 1) - 1}:0] pv; reg [{max(len(pos), 1) - 1}:0] epo, apo;",
            "  reg [2*%d-1:0] fl;" % L]
    out.append("  task pulse; begin #5 %s = 1; #5 %s = 0; end endtask" % (clk_port, clk_port))
    asg = "".join(f" {p}{'[%d]' % i if len(ports[p]['bits']) > 1 else ''} = pv[{j}];" for j, (p, i, _) in enumerate(pis))
    rd = "".join(f" apo[{j}] = {p}{'[%d]' % i if len(ports[p]['bits']) > 1 else ''};" for j, (p, i, _) in enumerate(pos))
    out.append(f"  task run_pat(input [{max(len(pis), 1) - 1}:0] p, input [{L - 1}:0] s, input [{max(len(pos), 1) - 1}:0] ep, input [{L - 1}:0] c);")
    out.append("    begin")
    out.append("      scan_en = 1; pv = p; st = s; cap = c; epo = ep;")
    out.append(f"      for (k = {L - 1}; k >= 0; k = k - 1) begin scan_in = st[k]; pulse; end")
    out.append(f"      scan_en = 0;{asg} #1;{rd}")
    out.append("      if (apo !== epo) errs = errs + 1;")
    out.append("      pulse; scan_en = 1; scan_in = 0;")
    out.append(f"      for (k = 0; k < {L}; k = k + 1) begin if (scan_out !== cap[{L - 1} - k]) errs = errs + 1; pulse; end")
    out.append("      npat = npat + 1;")
    out.append("    end endtask")
    out.append("  initial begin")
    out.append(f"    {clk_port} = 0; scan_en = 1; scan_in = 0;")
    for p, d in ports.items():
        if d["direction"] == "input" and p not in (clk_port, "scan_en", "scan_in"):
            out.append(f"    {p} = {('%d' % ({0: 1, 1: 0}[rst_ports[p]])) if p in rst_ports else 0};")      # reset 先作用
    out.append("    #12;")
    for p, inact in rst_ports.items():
        out.append(f"    {p} = {inact};")
    out.append("    #3;")
    # flush test：交替圖樣 shift 2L 週期，scan_out 必須是 scan_in 延遲 L 週期
    out.append(f"    for (k = 0; k < {2 * L}; k = k + 1) begin scan_in = ((k / 2) % 2) ^ (k % 3 == 0); fl[k] = scan_in; "
               f"if (k >= {L} && scan_out !== fl[k - {L}]) flush_errs = flush_errs + 1; pulse; end")
    ev = [m.sim({n: p.get(n, 0) for n in m.free}, 1) for p in pats]
    for p, v in zip(pats, ev):
        pvv = "".join(str(p.get(n, 0)) for _, _, n in reversed(pis)) or "0"
        sv = "".join(str(p.get(q, 0)) for _, q, _ in reversed(m.qs))
        epo = "".join(str(v[n]) for _, _, n in reversed(pos)) or "0"
        cp = "".join(str(v[d] if isinstance(d, int) else 0) for _, _, d in reversed(m.qs))
        out.append(f"    run_pat({max(len(pis), 1)}'b{pvv}, {L}'b{sv}, {max(len(pos), 1)}'b{epo}, {L}'b{cp});")
    out += ['    $display("RESULT scan_chain_length = %0d", ' + str(L) + ');', '    $display("RESULT scan_flush_errors = %0d", flush_errs);',
            '    $display("RESULT scan_patterns_applied = %0d", npat);', '    $display("RESULT scan_mismatches = %0d", errs);', "    $finish;", "  end", "endmodule"]
    return "\n".join(out) + "\n"


def run(rtl: Path, top: str, outdir: Path, seed: int = 1) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    if not have("yosys") or not have("iverilog"):
        return {"ok": False, "why": "缺 yosys/iverilog"}
    base = outdir / "scan_base.json"
    ok, log = synth_json(rtl, top, base)
    if not ok:
        return {"ok": False, "why": "yosys 合成失敗：" + log[-400:]}
    chain = insert_scan(base, top, outdir / "scan.json")
    rc, log = sh(["yosys", "-q", "-p", f"read_json scan.json; write_verilog -noattr {top}_scan.v"], outdir, 120)
    if rc != 0:
        return {"ok": False, "why": "scan netlist 輸出失敗：" + log[-400:]}
    m0 = Model(base, top)
    a = atpg(m0, seed=seed)
    total = len(a["faults"])
    nd, nu = len(a["det"]), len(a["untestable"])
    pats = a["patterns"] if a["patterns"] else []
    allp = (a.get("rand_patterns") or [])[:0] + a["patterns"]
    # 隨機圖樣中真正有貢獻的不單獨保留；為了讓掃描模式驗證涵蓋全部故障，把 SAT 圖樣 + 前 64 筆隨機圖樣都跑
    allp = (a.get("rand_patterns") or []) + a["patterns"]
    ms = Model(outdir / "scan.json", top, scanned=True)
    # 掃描模型要用「原始 flop 順序」；Model.qs 順序以 cells 字典順序為準，這裡改成 chain 順序
    order = {f["cell"]: f["index"] for f in chain["flops"]}
    ms.qs = sorted(ms.qs, key=lambda t: order[t[0]])
    ms.qs = [(k, q, next(f["d"] for f in chain["flops"] if f["cell"] == k)) for k, q, _ in ms.qs]
    tb = build_tb(ms, chain, allp, top)
    (outdir / "scan_tb.sv").write_text(tb, encoding="utf-8")
    rc, clog = sh(["iverilog", "-g2012", "-o", "scan.vvp", f"{top}_scan.v", "scan_tb.sv"], outdir, 120)
    res = {}
    if rc == 0:
        rc2, out = sh(["vvp", "scan.vvp"], outdir, 300)
        res = {k: int(v) for k, v in re.findall(r"RESULT (\w+) = (\d+)", out)}
    (outdir / "atpg_patterns.txt").write_text(
        "# 每行一個圖樣：PI(按 free_pi 順序) | scan 載入狀態(ff0..ffL-1)\n# PI 順序：" + ", ".join(f"{p}[{i}]" for p, i, n in m0.pi if n in set(m0.free_pi)) + "\n" +
        "\n".join("".join(str(p.get(n, 0)) for n in m0.free_pi) + " | " + "".join(str(p.get(q, 0)) for _, q, _ in ms.qs) for p in allp) + "\n", encoding="utf-8")
    fc = round(100.0 * nd / total, 2) if total else 100.0
    tc = round(100.0 * nd / (total - nu), 2) if total - nu else 100.0
    return {"ok": rc == 0 and bool(res), "why": "" if rc == 0 else "scan 模擬編譯失敗：" + clog[-400:], "faults": total, "detected": nd, "untestable": nu,
            "untestable_list": [f"net{n} sa{s}" for n, s in a["untestable"]][:30], "aborted": len(a["aborted"]), "fault_cov": fc, "test_cov": tc,
            "rand_cov": a["rand_cov"], "sat_patterns": len(a["patterns"]), "patterns": len(allp), "sat": a["sat"], "chain": len(chain["flops"]),
            "scan_sim": res, "pis": len(m0.free_pi), "pos": len(m0.po)}
