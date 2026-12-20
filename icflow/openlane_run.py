"""OpenLane 2 執行與結果收集。只信任 metrics.json 的數字；找不到的 key 一律標 UNKNOWN，不會當作 PASS。"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import struct
from pathlib import Path

from .common import WORK, cfg, have, sh, wjson

RUN_TAG = "day2"


def prepare(rtl: Path, c: dict) -> Path:
    d = WORK / "openlane"
    shutil.rmtree(d, ignore_errors=True)
    (d / "src").mkdir(parents=True)
    shutil.copy(rtl, d / "src" / rtl.name)
    wjson(d / "config.json", {
        "DESIGN_NAME": c["design"]["name"], "VERILOG_FILES": f"dir::src/{rtl.name}", "CLOCK_PORT": "clk",
        "CLOCK_PERIOD": c["design"]["clock_period_ns"], "PDK": c["design"]["pdk"], "FP_CORE_UTIL": 35,
    })
    return d


def available() -> str:
    if os.environ.get("OPENLANE_CMD"):
        return os.environ["OPENLANE_CMD"]
    rc, _ = sh(["python3", "-c", "import openlane"], timeout=30)
    print(f"[openlane] import openlane rc={rc}, docker={have('docker')}, openroad={have('openroad')}", flush=True)
    if rc == 0 and have("docker"):
        return "python3 -m openlane --dockerized"
    if rc == 0 and have("openroad") and have("yosys"):
        return "python3 -m openlane"
    return ""


def wrap_tty(argv: list[str]) -> list[str]:
    """openlane --dockerized 內部用 `docker run -ti`；GitHub Actions 沒有 TTY 會報 "the input device is not a TTY"。
    用 util-linux 的 script 配一個偽終端機（-e 保留子程式的結束碼）。"""
    if "--dockerized" in argv and have("script"):
        return ["script", "-qefc", shlex.join(argv), "/dev/null"]
    return argv


def run(d: Path, cmd: str, timeout: int = 3300) -> dict:
    env = {k: os.environ[k] for k in ("PDK_ROOT", "DOCKER_HOST", "XDG_RUNTIME_DIR", "USER") if os.environ.get(k)}
    rc, log = sh(wrap_tty(cmd.split() + ["--run-tag", RUN_TAG, "config.json"]), d, timeout, env=env)
    (d / "openlane.log").write_text(log, encoding="utf-8")
    print(f"[openlane] rc={rc}  PDK_ROOT={env.get('PDK_ROOT', '(未設定)')}\n" + "\n".join(log.splitlines()[-60:]), flush=True)
    return {"rc": rc, "log": log}


def run_dir(d: Path) -> Path | None:
    p = d / "runs" / RUN_TAG
    return p if p.exists() else None


def flat_metrics(rd: Path) -> dict:
    m = next(iter(sorted(rd.glob("**/final/metrics.json"))), None)
    return json.loads(m.read_text(encoding="utf-8")) if m else {}


def keys(metrics: dict, pattern: str) -> dict:
    r = re.compile(pattern)
    return {k: v for k, v in metrics.items() if r.search(k) and isinstance(v, (int, float))}


def gds_files(rd: Path) -> list[Path]:
    return sorted(rd.glob("**/final/gds/*.gds")) or sorted(rd.glob("**/final/klayout_gds/*.gds"))


SKIP_NAMES = ("state_in", "state_out", "config.json", "process_stats", "runtime.txt", "resolved.json", "warnings.log")
# 以步驟資料夾名稱分類（OpenLane 步驟資料夾形如 54-openroad-stapostpnr、62-magic-drc、68-netgen-lvs）
STEP_KEYS = {"floorplan": ("floorplan",), "STA": ("stapostpnr", "stamidpnr", "stoprepnr", "sta-"), "DRC": ("magic-drc", "klayout-drc"),
             "LVS": ("netgen-lvs",), "IR": ("irdropreport",), "pnr": ("globalplacement", "global-placement", "globalrouting", "detailedrouting", "cts", "resizer", "repairdesign")}


def find_reports(rd: Path, *substr: str, limit: int = 6, max_bytes: int = 400_000) -> list[Path]:
    """只挑真正的報告（.rpt/.log/.md/.txt，優先 reports/ 子資料夾），排除 state_in/config.json 這類狀態檔。"""
    out = []
    for p in sorted(rd.rglob("*")):
        rel = str(p.relative_to(rd)).lower()
        if not p.is_file() or p.suffix not in (".rpt", ".log", ".txt", ".md") or p.stat().st_size > max_bytes:
            continue
        if any(x in rel for x in SKIP_NAMES) or not any(sub in rel for sub in substr):
            continue
        out.append(p)
    out.sort(key=lambda q: (0 if q.suffix == ".rpt" else 1, str(q)))
    return out[:limit]


# OpenLane 2 的 final/ 輸出：副檔名 → 交付子資料夾（corner 子資料夾會變成檔名前綴）
PACKAGE_KINDS = {"gds": ("gds", ".gds"), "klayout_gds": ("gds", ".gds"), "lef": ("lef", ".lef"), "lib": ("lib", ".lib"), "def": ("def", ".def"),
                 "spef": ("spef", ".spef"), "sdf": ("sdf", ".sdf"), "pnl": ("netlist_powered", ".v"), "nl": ("netlist", ".v"), "sdc": ("sdc", ".sdc")}


def collect_package(rd: Path, dest: Path, max_bytes: int = 8_000_000) -> list[dict]:
    """把 OpenLane final/ 的交付檔複製成業界慣用的資料夾結構，回傳清單（含 sha256）。只複製實際存在的檔案。"""
    out, seen = [], set()
    finals = sorted(rd.glob("**/final")) if rd else []
    if not finals:
        return out
    fin = finals[0]
    for sub, (folder, ext) in PACKAGE_KINDS.items():
        for f in sorted((fin / sub).rglob("*")) if (fin / sub).exists() else []:
            if not f.is_file() or f.suffix != ext or f.stat().st_size > max_bytes:
                continue
            rel = f.relative_to(fin / sub)
            name = "__".join(rel.parts)                    # 例：nom_tt_025C_1v80/sar_ctrl.spef → nom_tt_025C_1v80__sar_ctrl.spef
            key = (folder, name)
            if key in seen:
                continue
            seen.add(key)
            tgt = dest / folder / name
            tgt.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, tgt)
            out.append({"path": f"{folder}/{name}", "bytes": tgt.stat().st_size, "sha256": hashlib.sha256(tgt.read_bytes()).hexdigest()})
    return out


def gds_bbox_um(p: Path) -> tuple[float, float] | None:
    """最小 GDSII 解析：取所有 XY 座標範圍，單位用 UNITS 記錄換算成 um。"""
    data, i, xs, ys, db_m = p.read_bytes(), 0, [], [], 1e-9
    while i + 4 <= len(data):
        n, rt = struct.unpack(">HB", data[i:i + 3])
        if n < 4:
            break
        body = data[i + 4:i + n]
        if rt == 0x03 and len(body) >= 16:       # UNITS: [user units per db unit][db unit in meters] 各 8-byte excess-64 real
            def real(b):
                sign = -1 if b[0] & 0x80 else 1
                exp = (b[0] & 0x7F) - 64
                mant = int.from_bytes(b[1:8], "big") / (1 << 56)
                return sign * mant * (16 ** exp)
            db_m = real(body[8:16])
        elif rt == 0x10:
            pts = struct.unpack(f">{len(body) // 4}i", body)
            xs += pts[0::2]; ys += pts[1::2]
        i += n
    if not xs:
        return None
    k = db_m * 1e6
    return ((max(xs) - min(xs)) * k, (max(ys) - min(ys)) * k)
