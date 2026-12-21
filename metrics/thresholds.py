"""The PW04 threshold table: ``config/thresholds_pw04.csv``.

Every rule value the PW04 verdict code uses is read from this one table, so an answer from
Methodology is a change to the table and a rerun. The run stops if the code asks for a setting
the table does not have, or if the table has a setting no code reads.

A value is read as text for units ``zone`` and ``reference``, as a tuple for unit ``list`` (items split on ``;``),
otherwise as a number: a whole number when written without a decimal point, else a float.
Set the environment variable ``THRESHOLDS_PW04`` to read another copy of the table (tests).
"""
from __future__ import annotations

import csv
import math
import os
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config" / "thresholds_pw04.csv"
COLUMNS = ["gate", "setting", "value", "unit", "status", "set_by", "source", "meaning"]
STATUSES = {"working", "decided"}


def table_path() -> Path:
    return Path(os.environ.get("THRESHOLDS_PW04", DEFAULT_PATH))


def rows(path: Path | None = None) -> list[dict]:
    """All rows of the table, as text, after checking its columns and statuses."""
    path = path or table_path()
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path}: columns must be {COLUMNS}, found {reader.fieldnames}")
        out = list(reader)
    bad = [r["setting"] for r in out if r["status"] not in STATUSES]
    if bad:
        raise ValueError(f"{path}: status must be one of {sorted(STATUSES)}: {bad}")
    return out


def parse(value: str, unit: str):
    if unit == "list":
        return tuple(v.strip() for v in value.split(";"))
    if unit in ("zone", "reference"):
        return value
    try:
        return int(value)
    except ValueError:
        return float(value)


def pct_text(share: float, cut: float | None = None) -> str:
    """A share as a whole percent, for the reason columns. If rounding would bring a value
    below ``cut`` up to the cut-off ("60%, needs 60%"), show one decimal, rounded down.
    A share above 0 that would round to 0% is shown as "under 1%" (some trading is not none)."""
    p = share * 100
    if cut is not None and p < round(cut * 100, 9) <= round(p):
        return f"{math.floor(p * 10) / 10:.1f}%"
    if 0 < p < 0.5:
        return "under 1%"
    return f"{p:.0f}%"


def read(gate: str, settings: list[str], path: Path | None = None) -> dict:
    """The values of one gate's settings. Missing, unknown or repeated settings are an error."""
    path = path or table_path()
    mine = [r for r in rows(path) if r["gate"] == gate]
    names = [r["setting"] for r in mine]
    repeated = sorted(n for n, k in Counter(names).items() if k > 1)
    missing = sorted(set(settings) - set(names))
    unknown = sorted(set(names) - set(settings))
    if repeated or missing or unknown:
        raise ValueError(f"{path}, {gate}: missing {missing}, unknown {unknown}, repeated {repeated}")
    return {r["setting"]: parse(r["value"], r["unit"]) for r in mine}
