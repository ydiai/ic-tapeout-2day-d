"""把 sp 解答畫成「連接圖」與「響應圖」（純 Python 產生 SVG，不需額外套件）。
連接圖是依網表連線自動排版的示意圖（非正式電路圖符號排版）；響應圖由 ngspice 重跑取得。"""
from __future__ import annotations
import math
import re
import subprocess
import tempfile
from html import escape
from pathlib import Path

TWO = set("RCLDVIB")
KIND = {"R": "電阻", "C": "電容", "L": "電感", "V": "電壓源", "I": "電流源", "E": "VCVS", "G": "VCCS",
        "M": "MOS", "Q": "BJT", "D": "二極體", "S": "開關", "X": "子電路", "B": "行為源", "F": "CCCS", "H": "CCVS"}
COL = {"R": "#d97706", "C": "#2563eb", "L": "#7c3aed", "V": "#16a34a", "I": "#16a34a", "E": "#db2777",
       "G": "#db2777", "M": "#dc2626", "Q": "#dc2626", "D": "#0891b2", "X": "#475569"}


def parse(text: str) -> list[dict]:
    els, inctl = [], False
    for i, ln in enumerate(text.splitlines()):
        s = ln.strip()
        low = s.lower()
        if low.startswith(".control"): inctl = True; continue
        if low.startswith(".endc"): inctl = False; continue
        if inctl or not s or s[0] in "*.+;$" or i == 0 and s.startswith("*"): continue
        t = s.split()
        k = t[0][0].upper()
        if k not in KIND or len(t) < 3: continue
        npin = {"M": 4, "Q": 3, "E": 4, "G": 4, "S": 4}.get(k, 2)
        if k == "X":
            pins = [x for x in t[1:] if "=" not in x][:-1]
            val = [x for x in t[1:] if "=" not in x][-1:]
        else:
            pins, val = t[1:1 + npin], t[1 + npin:2 + npin] if k in "RCLEG" else t[1 + npin:3 + npin]
        els.append({"name": t[0], "kind": k, "pins": [p.lower() if p != "0" else "0" for p in pins],
                    "val": " ".join(val)[:22]})
    return els


def _gnd(n): return n in ("0", "gnd")


def layout(els):
    nodes = {}
    for e in els:
        for p in e["pins"]: nodes.setdefault(p, []).append(e)
    sig = [n for n in nodes if not _gnd(n)]
    # BFS 由輸入源的非地節點開始
    start = None
    for e in els:
        if e["kind"] in "VI" and e["name"].lower().startswith(("vin", "vi", "vs", "iin")):
            start = next((p for p in e["pins"] if not _gnd(p)), None); break
    if start is None and sig: start = sig[0]
    depth, q = {start: 0}, [start]
    while q:
        n = q.pop(0)
        for e in nodes.get(n, []):
            if e["kind"] in "VI" and any(_gnd(p) for p in e["pins"]): continue
            for p in e["pins"]:
                if not _gnd(p) and p not in depth: depth[p] = depth[n] + 1; q.append(p)
    mx = max(depth.values(), default=0)
    for n in sig: depth.setdefault(n, mx + 1)
    cols = {}
    for n in sig: cols.setdefault(depth[n], []).append(n)
    pos = {}
    for d, ns in cols.items():
        for j, n in enumerate(sorted(ns)): pos[n] = (110 + d * 200, 90 + j * 110)
    return pos, nodes


def circuit_svg(sp_text: str, title: str = "") -> str:
    els = parse(sp_text)
    if not els: return ""
    pos, _ = layout(els)
    W = max([x for x, _ in pos.values()] + [200]) + 140
    H = max([y for _, y in pos.values()] + [100]) + 120
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" font-family="sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="10" y="18" font-size="14" font-weight="bold">{escape(title)}</text>',
         f'<text x="10" y="{H-8}" fill="#666" font-size="10">連接圖：依網表連線自動排版（元件為色塊，非正式電路符號）；虛線接地＝GND</text>']
    gi = 0
    used = []
    for e in els:
        c = COL.get(e["kind"], "#475569")
        pp = [p for p in e["pins"] if not _gnd(p) and p in pos]
        gp = [p for p in e["pins"] if _gnd(p)]
        pts = [pos[p] for p in pp]
        if not pts: continue
        cx = sum(x for x, _ in pts) / len(pts)
        cy = sum(y for _, y in pts) / len(pts)
        if len(pts) == 1:
            cx, cy = pts[0][0], pts[0][1] + 60
        while any(abs(cx - ux) < 60 and abs(cy - uy) < 32 for ux, uy in used):
            cy += 36
        used.append((cx, cy))
        for (x, y) in pts:
            o.append(f'<line x1="{x}" y1="{y}" x2="{cx}" y2="{cy}" stroke="#333"/>')
        if gp:
            o.append(f'<line x1="{cx}" y1="{cy+12}" x2="{cx}" y2="{cy+28}" stroke="#999" stroke-dasharray="4"/><text x="{cx-6}" y="{cy+42}" fill="#666">GND</text>')
        o.append(f'<rect x="{cx-26}" y="{cy-12}" width="52" height="24" rx="4" fill="{c}" fill-opacity="0.15" stroke="{c}"/>')
        o.append(f'<text x="{cx}" y="{cy-1}" text-anchor="middle" font-weight="bold" fill="{c}">{escape(e["name"])}</text>')
        o.append(f'<text x="{cx}" y="{cy+10}" text-anchor="middle" font-size="9" fill="#333">{escape(e["val"])}</text>')
    for n, (x, y) in pos.items():
        o.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#111"/><text x="{x+8}" y="{y-8}" fill="#111" font-weight="bold">{escape(n)}</text>')
    o.append("</svg>")
    return "\n".join(o)


def pick_node(els) -> str | None:
    names = {p for e in els for p in e["pins"]}
    for c in ("out", "vout", "vo", "output", "outp", "y"):
        if c in names: return c
    deg = {}
    for e in els:
        for p in e["pins"]:
            if not _gnd(p): deg[p] = deg.get(p, 0) + 1
    vs = {p for e in els if e["kind"] in "VI" for p in e["pins"]}
    cand = [n for n in deg if n not in vs]
    return max(cand, key=lambda n: deg[n]) if cand else None


def run_curve(sp_text: str, node: str, timeout=60):
    """去掉 .control，重跑並取出 (x, y, kind)。失敗回 None。"""
    body = re.sub(r"(?is)\.control.*?\.endc", "", sp_text)
    body = re.sub(r"(?im)^\.end\s*$", "", body)
    ac = re.search(r"(?im)^\.ac\b", body) is not None
    tr = re.search(r"(?im)^\.tran\b", body) is not None
    if not (ac or tr): return None
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "r.txt"
        expr = f"vdb({node})" if ac else f"v({node})"
        ctl = f".control\nrun\nwrdata {out} {expr}\nquit\n.endc\n.end\n"
        (Path(d) / "m.cir").write_text(body + "\n" + ctl)
        try:
            subprocess.run(["ngspice", "-b", "m.cir"], cwd=d, capture_output=True, timeout=timeout)
        except Exception:
            return None
        if not out.exists(): return None
        xs, ys = [], []
        for ln in out.read_text().splitlines():
            t = ln.split()
            try: xs.append(float(t[0])); ys.append(float(t[1]))
            except Exception: pass
    return (xs, ys, "ac" if ac else "tran") if len(xs) > 3 else None


def response_svg(sp_text: str, title: str = "") -> str:
    els = parse(sp_text)
    node = pick_node(els)
    if not node: return ""
    r = run_curve(sp_text, node)
    if not r: return ""
    xs, ys, kind = r
    W, H, L, R, T, B = 640, 380, 70, 20, 40, 55
    logx = kind == "ac" and min(xs) > 0
    fx = (lambda v: math.log10(v)) if logx else (lambda v: v)
    x0, x1 = fx(min(xs)), fx(max(xs))
    ymin, ymax = min(ys), max(ys)
    if kind == "ac": ymin = max(ymin, ymax - 80)
    if ymax - ymin < 1e-12: ymax = ymin + 1
    pad = (ymax - ymin) * 0.05; ymin -= pad; ymax += pad
    px = lambda v: L + (fx(v) - x0) / (x1 - x0 or 1) * (W - L - R)
    py = lambda v: T + (1 - (min(max(v, ymin), ymax) - ymin) / (ymax - ymin)) * (H - T - B)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" font-family="sans-serif" font-size="11">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="10" y="20" font-size="14" font-weight="bold">{escape(title)} — v({node}) {"頻率響應 (dB)" if kind == "ac" else "暫態 (V)"}</text>']
    for i in range(6):
        v = ymin + (ymax - ymin) * i / 5; y = py(v)
        o.append(f'<line x1="{L}" y1="{y}" x2="{W-R}" y2="{y}" stroke="#e5e7eb"/><text x="{L-6}" y="{y+4}" text-anchor="end">{v:.3g}</text>')
    if logx:
        for e in range(math.ceil(x0), math.floor(x1) + 1):
            x = px(10 ** e)
            o.append(f'<line x1="{x}" y1="{T}" x2="{x}" y2="{H-B}" stroke="#e5e7eb"/><text x="{x}" y="{H-B+16}" text-anchor="middle">1e{e}</text>')
    else:
        for i in range(6):
            v = min(xs) + (max(xs) - min(xs)) * i / 5; x = px(v)
            o.append(f'<text x="{x}" y="{H-B+16}" text-anchor="middle">{v:.3g}</text>')
    step = max(1, len(xs) // 800)
    pts = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in list(zip(xs, ys))[::step])
    o.append(f'<polyline points="{pts}" fill="none" stroke="#2563eb" stroke-width="2"/>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-12}" text-anchor="middle">{"頻率 (Hz)" if kind == "ac" else "時間 (s)"}</text>')
    o.append(f'<text x="10" y="{H-30}" fill="#666" font-size="10">TT 情境、ngspice 重跑；理想/level-1 模型，非實際製程</text></svg>')
    return "\n".join(o)


def write_all(d: Path, sp_text: str, title: str) -> list[str]:
    made = []
    for name, fn in (("circuit.svg", circuit_svg), ("response.svg", response_svg)):
        try:
            s = fn(sp_text, title)
        except Exception:
            s = ""
        if s:
            (d / name).write_text(s, encoding="utf-8"); made.append(name)
    return made
