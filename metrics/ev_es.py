"""EV and ES95 of a list of results, and the real contract years of a zone (docs/methods/ev-es-note.md).

    python -m metrics.ev_es --zone SE3
"""
from __future__ import annotations

import argparse
import math
from collections.abc import Iterable

import numpy as np
import pandas as pd

from metrics.gate2_verdict import CONTRACT_YEARS, CR, IND_DIR, PRICE
from metrics.gate4_backtest import CRISIS_CONTRACT_YEARS

PERIODS = ("year", "month", "week")
TAIL_SHARE = 0.05   # worst 5 %, reference-portfolio-spec-v1 section 4.2
MIN_YEARS = 200     # reference-portfolio-spec-v1 section 4.1 [choice]

RETURNS_FILE = IND_DIR / "gate4_backtest_returns_2026-11-15.csv"
SCREEN_FILE = IND_DIR / "gate2_screen_2026-11-15.csv"


def summary(results: Iterable[float], period: str) -> dict:
    """Mean, median and average of the worst 5 % of the results; a loss is negative."""
    if period not in PERIODS:
        raise ValueError(f"unknown period {period!r}, use one of {PERIODS}")
    x = np.sort(np.array(list(results), dtype=float))
    n = len(x)
    if n == 0:
        raise ValueError("no results")
    if not np.isfinite(x).all():
        raise ValueError("results contain a missing or infinite value; remove it before calling")

    # round() first, so that a floating-point error never adds one result to the tail
    n_tail = math.ceil(round(TAIL_SHARE * n, 9))
    es95, note = float(x[:n_tail].mean()), ""
    if period == "year" and n < MIN_YEARS:
        es95, note = math.nan, f"{n} years, needs {MIN_YEARS}"
    return {"period": period, "n": n, "mean": float(x.mean()), "median": float(np.median(x)),
            "n_tail": n_tail, "es95": es95, "es95_note": note}


def contract_years(zone: str) -> pd.DataFrame:
    """Return, PPA price and result per MWh of expected wind output, one row per contract year."""
    returns = pd.read_csv(RETURNS_FILE).set_index("zone")
    if zone not in returns.index:
        raise ValueError(f"unknown zone {zone!r}, use one of {sorted(returns.index)}")
    screen = pd.read_csv(SCREEN_FILE)
    screen = screen[screen["zone"] == zone].set_index("year")
    ppa = screen[CR] * screen[PRICE]
    out = pd.DataFrame({
        "return": [returns.loc[zone, f"return_{y}"] for y in CONTRACT_YEARS],
        "ppa_price_eur_mwh": [ppa.get(y - 1, math.nan) for y in CONTRACT_YEARS],
    }, index=pd.Index(CONTRACT_YEARS, name="contract_year"))
    out["result_eur_mwh"] = out["return"] * out["ppa_price_eur_mwh"]
    return out


def summary_rows(years: pd.DataFrame) -> pd.DataFrame:
    """Summary in both units, for all years, without 2021, and without the crisis years."""
    crisis = " and ".join(str(y) for y in CRISIS_CONTRACT_YEARS)
    cases = {"all years": (), "without 2021": (2021,), f"without {crisis}": CRISIS_CONTRACT_YEARS}
    rows = []
    for unit in ("return", "result_eur_mwh"):
        for name, removed in cases.items():
            rows.append({"unit": unit, "years": name,
                         **summary(years[unit].drop(list(removed), errors="ignore"), "year")})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zone", default="SE3")
    args = ap.parse_args(argv)
    try:
        years = contract_years(args.zone)
    except ValueError as err:
        ap.error(str(err))
    empty = years.index[years["result_eur_mwh"].isna()].tolist()
    print(f"{args.zone}, real contract years")
    print(years.to_string(formatters={"return": "{:+.1%}".format,
                                      "ppa_price_eur_mwh": "{:.2f}".format,
                                      "result_eur_mwh": "{:+.2f}".format}))
    if empty:
        print(f"no result, left out of the summary: {empty}")
    print()
    print(summary_rows(years.dropna()).to_string(index=False, float_format="{:+.4f}".format))


if __name__ == "__main__":
    main()
