"""Token 額度管控：每個 day 一個上限；超過就拒絕呼叫（該階段的 LLM 文件標為略過），不會把整天額度燒光。"""
from __future__ import annotations

import datetime as dt
import os

from .common import STATE, rw_json, wjson

P = STATE / "tokens.json"


class BudgetExceeded(Exception):
    pass


class Ledger:
    def __init__(self, key: str, cap: int):
        self.key = key
        self.cap = int(os.environ.get(f"IC_{key.upper()}_TOKENS", "").strip() or cap)     # 可用 repo Variable IC_ISSUE_TOKENS / IC_SOLVE_TOKENS / IC_DAY1_TOKENS… 臨時調高
        self.day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        raw = rw_json(P, {}) or {}
        # 新格式：{"2026-12-20": {"solve": 123}}；舊格式（無日期的累計值）一律忽略，避免永久佔用額度
        self.data = {d: v for d, v in raw.items() if isinstance(v, dict) and d >= self._cutoff()}

    @staticmethod
    def _cutoff() -> str:
        return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%d")

    @property
    def used(self) -> int:
        return int(self.data.get(self.day, {}).get(self.key, 0))

    def check(self, est: int) -> None:
        if self.used + est > self.cap:
            raise BudgetExceeded(f"{self.key} 今日（UTC {self.day}）額度 {self.cap} tokens 不足（已用 {self.used}，本次預估 {est}）")

    def charge(self, n: int) -> None:
        self.data.setdefault(self.day, {})[self.key] = self.used + int(n)
        wjson(P, self.data)
