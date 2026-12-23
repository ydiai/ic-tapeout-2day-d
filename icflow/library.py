"""範例庫：已用工具驗證過的 analog / digital / mixed / rf 參考設計（library/<id>/meta.yaml + design.<ext>）。
solver_agent 解題時依領域、格式與關鍵字挑 1~2 個放進 prompt，當「寫法與結構」的參考（few-shot）。
範例只示範做法：RESULT 名稱、規格數值、電路參數都必須依本題重新設計，驗收仍由工具判定。"""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

LIB = Path(os.environ.get("IC_LIBRARY_DIR", Path(__file__).resolve().parents[1] / "library"))   # 範例庫隨程式碼發佈，不放在 IC_ROOT（輸出目錄）
LANG = {"sp": "spice", "sv": "systemverilog", "py": "python"}


def load_all(lib: Path | None = None) -> list[dict]:
    out = []
    for d in sorted((lib or LIB).glob("*/meta.yaml")):
        m = yaml.safe_load(d.read_text(encoding="utf-8")) or {}
        f = d.parent / f"design.{m.get('format', '')}"
        if f.exists():
            m["code"] = f.read_text(encoding="utf-8")
            m["dir"] = str(d.parent)
            out.append(m)
    return out


def _words(text: str) -> set[str]:
    return {w for w in re.split(r"[^0-9a-zA-Z一-鿿]+", text.lower()) if len(w) >= 2}


def select(issue: dict, k: int = 2, lib: Path | None = None) -> list[dict]:
    """同格式（sp/sv/py）才考慮；同領域 +3、每個關鍵字命中 +1；沒有任何命中就不放（避免雜訊）。"""
    fmt = issue.get("solver_format")
    text = " ".join([str(issue.get("title", "")), str(issue.get("theme", "")), str(issue.get("scenario", "")),
                     " ".join(s.get("name", "") for s in issue.get("specs", []))]).lower()
    ws = _words(text)
    scored = []
    for m in load_all(lib):
        if m.get("format") != fmt:
            continue
        hits = sum(1 for kw in m.get("keywords", []) if str(kw).lower() in text or str(kw).lower() in ws)
        score = (3 if m.get("domain") == issue.get("domain") else 0) + hits
        if hits or m.get("domain") == issue.get("domain"):
            scored.append((score, hits, m))
    scored.sort(key=lambda x: (-x[0], -x[1], x[2]["id"]))
    return [m for _, _, m in scored[:k]]


def reference_text(issue: dict, k: int = 2, max_chars: int = 7000, lib: Path | None = None) -> tuple[str, list[str]]:
    """回傳 (放進 prompt 的文字, 使用的範例 id)。IC_LIBRARY=0 可關閉。"""
    if os.environ.get("IC_LIBRARY", "1") == "0":
        return "", []
    picks, parts, used, total = select(issue, k, lib), [], [], 0
    for m in picks:
        body = (f"## 範例 {m['id']}｜{m['title']}\n用途：{m['summary']}\n要點：\n" + "\n".join(f"- {x}" for x in m.get("lessons", [])) +
                (f"\n⚠ 範例的數值限制：{m['caveat']}" if m.get("caveat") else "") +
                f"\n```{LANG[m['format']]} name=design.{m['format']}\n{m['code'].rstrip()}\n```")
        if total + len(body) > max_chars and parts:
            continue
        parts.append(body)
        used.append(m["id"])
        total += len(body)
    if not parts:
        return "", []
    head = ("# 參考範例庫（已用工具驗證可執行；僅供學習寫法與結構）\n"
            "注意：不可直接抄。必須依本題規格重新設計電路/邏輯與參數；RESULT 名稱一律用本題 spec 的名稱；數值要由你的設計實際量測得到。\n")
    return head + "\n\n".join(parts), used
