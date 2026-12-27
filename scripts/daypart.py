"""Which of the seven looks the profile wears, by the clock in Kolkata.

The README carries the current one in a comment (`<!-- THEME:evening -->`). Only scripts/refresh.py changes it; every generator reads it,
so the pieces drawn by different workflows always belong together.
"""
from __future__ import annotations
import datetime as dt
import os
import re
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")
START = [(5, "sunrise"), (7, "day"), (11, "noon"), (14, "afternoon"), (17, "evening"), (20, "night"), (23, "midnight")]    # first hour of each
PARTS = [name for _, name in START]
LIT = ("sunrise", "day", "noon", "afternoon")          # these use the daylight renders of the studio


def at(now: dt.datetime) -> str:
    h = now.astimezone(IST).hour
    return next((name for first, name in reversed(START) if h >= first), "midnight")


def current() -> str:
    """DAYPART from the environment, else what the README says, else the clock."""
    if os.environ.get("DAYPART") in PARTS:
        return os.environ["DAYPART"]
    m = re.search(r"<!-- THEME:(\w+) -->", README.read_text(encoding="utf-8")) if README.exists() else None
    return m.group(1) if m and m.group(1) in PARTS else at(dt.datetime.now(dt.timezone.utc))
