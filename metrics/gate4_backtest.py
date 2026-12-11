"""Gate 4 back-test of the zero-margin GBL contract, reported and not scored (rules-pw04 §3.4).

    python -m metrics.gate4_backtest                       # latest gate2_screen_*.csv
    python -m metrics.gate4_backtest --screen data/processed/indicators/gate2_screen_2026-11-15.csv

Same formula and inputs as the back-test in the PW04 hand-off (gate2_pw04_tables §6.2):
``metrics.gate2_verdict.backtest_returns``, s = 40 %, non-negative-hours capture rate, contract
year y struck on year y-1. The crisis switch (rules-pw04 §2) removes contract year
``crisis_year`` and ``crisis_year + 1`` (struck on crisis prices); the crisis year comes from
``config/thresholds_pw04.csv``.

Writes, in ``data/processed/indicators/``:
  gate4_backtest_returns_<screen date>.csv   zone x contract year: return (share of the PPA payment)
  gate4_backtest_summary_<screen date>.csv   zone x crisis setting: mean, worst year, std, years used
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from metrics.gate2_monthly import CRISIS_YEAR  # read from config/thresholds_pw04.csv
from metrics.gate2_verdict import (
    BASELOAD_SHARE,
    CONTRACT_YEARS,
    backtest_returns,
    latest_screen,
)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "processed" / "indicators"
CRISIS_CONTRACT_YEARS = (CRISIS_YEAR, CRISIS_YEAR + 1)


def returns_table(screen: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for zone, g in screen.groupby("zone", sort=False):
        r = backtest_returns(g.set_index("year").sort_index())
        rows.append({"zone": zone, **{f"return_{y}": r[y] for y in CONTRACT_YEARS}})
    return pd.DataFrame(rows)


def summary_table(ret: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for crisis in ("included", "excluded"):
        years = [y for y in CONTRACT_YEARS if not (crisis == "excluded" and y in CRISIS_CONTRACT_YEARS)]
        r = ret.set_index("zone")[[f"return_{y}" for y in years]]
        r.columns = years
        for zone, s in r.iterrows():
            v = s.dropna()
            rows.append({
                "zone": zone, "crisis_2022": crisis, "first_year": min(years), "last_year": max(years),
                "n_years": len(v), "n_years_possible": len(years),
                "mean_return": v.mean() if len(v) else float("nan"),
                "worst_return": v.min() if len(v) else float("nan"),
                "worst_year": int(v.idxmin()) if len(v) else pd.NA,
                "std_return": v.std() if len(v) > 1 else float("nan"),
                "baseload_share": BASELOAD_SHARE,
            })
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--screen", type=Path, default=None)
    args = ap.parse_args(argv)
    path = args.screen or latest_screen()
    stamp = path.stem.removeprefix("gate2_screen_")
    ret = returns_table(pd.read_csv(path))
    ret.to_csv(OUT_DIR / f"gate4_backtest_returns_{stamp}.csv", index=False)
    summ = summary_table(ret)
    summ.to_csv(OUT_DIR / f"gate4_backtest_summary_{stamp}.csv", index=False)
    print(summ[summ.zone.isin(["SE3", "NL", "ES", "PL"])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
