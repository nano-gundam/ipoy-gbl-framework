"""Edge cases of the PW04 rules: each value exactly at its cut-off and one step past it."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from harmonise.clock import MARKET_TZ
from metrics import thresholds
from metrics.gate2_monthly import (
    MIN_HIST_MONTHS,
    MIN_RECENT_MONTHS,
    compare,
    zone_months,
)

ROOT = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------- #
# Valid month: 98 % of hours, including the clock-change months
# --------------------------------------------------------------------------- #
def _month(month: str, missing_hours: int = 0, missing_per_day: int = 0):
    """Hourly and native frames for one local month; prices removed as asked."""
    start = pd.Timestamp(month, tz=MARKET_TZ)
    end = start + pd.offsets.MonthBegin(1)
    idx = pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="h", inclusive="left")
    price = pd.Series(50 + 20 * np.sin(np.arange(len(idx)) / 3), index=idx)
    if missing_hours:
        price.iloc[:missing_hours] = np.nan
    if missing_per_day:                                   # one hour gone in each of the first days
        day = pd.Index(idx.tz_convert(MARKET_TZ).date)
        first_hour = ~pd.Series(day).duplicated().to_numpy()
        days = sorted(set(day))[:missing_per_day]
        price[first_hour & np.isin(day, days)] = np.nan
    hourly = pd.DataFrame({"price_eur_mwh": price, "gen_wind_onshore_mw": 100 + 50 * np.cos(np.arange(len(idx)))})
    native = pd.DataFrame({"price_eur_mwh": price, "mtu_minutes": 60}, index=idx)
    return zone_months(hourly, native, "ES").iloc[0]


@pytest.mark.parametrize("month, hours, need", [
    ("2025-01", 744, 730), ("2025-04", 720, 706), ("2025-02", 672, 659),
    ("2025-03", 743, 729),          # spring clock change
    ("2025-10", 745, 731),          # autumn clock change
])
def test_month_valid_at_98_percent_and_empty_one_hour_short(month, hours, need):
    ok = _month(month, missing_hours=hours - need)
    short = _month(month, missing_hours=hours - need + 1)
    assert ok["expected_hours"] == hours
    assert not np.isnan(ok["price_mean_eur_mwh"]) and not np.isnan(ok["capture_rate_wind_onshore"])
    assert np.isnan(short["price_mean_eur_mwh"]) and np.isnan(short["capture_rate_wind_onshore"])
    assert short["flag_low_coverage_wind"]


# --------------------------------------------------------------------------- #
# Spread month: 90 % of valid days
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("month, ok_missing", [
    ("2025-04", 3),                 # 27 of 30 days = exactly 90 %
    ("2025-01", 3),                 # 28 of 31 days; 27 would be 87 %
])
def test_spread_needs_90_percent_of_valid_days(month, ok_missing):
    ok = _month(month, missing_per_day=ok_missing)
    short = _month(month, missing_per_day=ok_missing + 1)
    assert ok["n_spread_days"] == pd.Period(month).days_in_month - ok_missing
    assert not np.isnan(ok["spread_4h_eur_mwh"])
    assert np.isnan(short["spread_4h_eur_mwh"])


# --------------------------------------------------------------------------- #
# Window minimums: 9 of 12 recent months, 48 historical months
# --------------------------------------------------------------------------- #
def _scores(es_missing: slice) -> dict:
    months = [str(p) for p in pd.period_range("2020-01", periods=60, freq="M")]
    es = np.full(60, 0.95)
    es[es_missing] = np.nan
    monthly = pd.DataFrame({
        "zone": ["SE3"] * 60 + ["ES"] * 60, "month": months * 2,
        "year": [int(m[:4]) for m in months] * 2,
        "capture_rate_wind_onshore": np.r_[np.full(60, 0.90), es],
        "spread_4h_eur_mwh": 50.0})
    c = compare(monthly)
    c = c[(c.zone == "ES") & (c.indicator == "capture_rate") & (c.crisis_2022 == "included")]
    return c.set_index("window")[["n_months", "score"]].to_dict("index")


def test_recent_window_scored_with_9_months_and_nd_with_8():
    assert MIN_RECENT_MONTHS == 9
    assert _scores(slice(-3, None))["recent"] == {"n_months": 9, "score": "2"}
    assert _scores(slice(-4, None))["recent"] == {"n_months": 8, "score": "ND"}


def test_historical_window_scored_with_48_months_and_nd_with_47():
    assert MIN_HIST_MONTHS == 48
    assert _scores(slice(0, 12))["historical"] == {"n_months": 48, "score": "2"}
    assert _scores(slice(0, 13))["historical"] == {"n_months": 47, "score": "ND"}


# --------------------------------------------------------------------------- #
# Capture-rate margin -2 % and own trend -2 points a year, exactly and just past
# --------------------------------------------------------------------------- #
SE3_VALUES = np.round(np.arange(0.50, 1.20, 0.001), 3)    # many pairs: rounding differs between them


def _share_at_least_as_good(ratio_to_se3: float) -> float:
    n = len(SE3_VALUES)
    months = [str(p) for p in pd.period_range("2020-01", periods=n, freq="M")]
    monthly = pd.DataFrame({
        "zone": ["SE3"] * n + ["ES"] * n, "month": months * 2, "year": [int(m[:4]) for m in months] * 2,
        "capture_rate_wind_onshore": np.r_[SE3_VALUES, np.round(SE3_VALUES * ratio_to_se3, 9)],
        "spread_4h_eur_mwh": 50.0})
    c = compare(monthly)
    row = c[(c.zone == "ES") & (c.indicator == "capture_rate") & (c.window == "historical")
            & (c.crisis_2022 == "included")].iloc[0]
    return row["share_at_least_as_good"]


def test_capture_rate_exactly_2_percent_below_se3_counts_as_at_least_as_good():
    assert _share_at_least_as_good(0.98) == 1.0
    assert _share_at_least_as_good(0.9799) == 0.0


@pytest.mark.parametrize("pts_per_year, flagged", [(-2.0, False), (-2.01, True)])
def test_own_trend_flag_exactly_at_minus_2_and_just_below(pts_per_year, flagged):
    months = [str(p) for p in pd.period_range("2019-01", periods=84, freq="M")]
    falling = [0.9 + pts_per_year / 100 * i / 12 for i in range(84)]
    monthly = pd.DataFrame({
        "zone": ["SE3"] * 84 + ["LT"] * 84, "month": months * 2, "year": [int(m[:4]) for m in months] * 2,
        "capture_rate_wind_onshore": [0.8] * 84 + falling, "spread_4h_eur_mwh": 50.0})
    c = compare(monthly)
    row = c[(c.zone == "LT") & (c.indicator == "capture_rate") & (c.window == "historical")
            & (c.crisis_2022 == "included")].iloc[0]
    assert row["own_trend_pts_per_year"] == pytest.approx(pts_per_year, abs=1e-9)
    assert bool(row["flag_falling_trend"]) is flagged


# --------------------------------------------------------------------------- #
# The verdicts read the table
# --------------------------------------------------------------------------- #
PROBE = """
import pandas as pd
from metrics.gate2_monthly import summarise
from metrics.futures_liquidity import score_ratio
g = pd.DataFrame({"month": [str(m) for m in pd.period_range("2025-01", periods=10, freq="M")],
                  "margin_pct": [1.0] * 9 + [-9.0]})          # 90 % of months at least as good
print(summarise(g, 2.0, 9)["score"], score_ratio(1.5))
"""


def _probe(table: Path | None = None) -> str:
    env = {**os.environ, **({"THRESHOLDS_PW04": str(table)} if table else {})}
    out = subprocess.run([sys.executable, "-c", PROBE], cwd=ROOT, env=env,
                         capture_output=True, text=True, check=True)
    return out.stdout.strip()


def test_verdicts_follow_a_changed_table(tmp_path):
    text = thresholds.DEFAULT_PATH.read_text(encoding="utf-8")
    changed = (text.replace("gate2,pass_share,0.60,", "gate2,pass_share,0.95,")
                   .replace("gate4,pass_ratio,1.0,", "gate4,pass_ratio,2.0,"))
    assert changed.count("0.95,") == 1 and changed != text
    table = tmp_path / "thresholds.csv"
    table.write_text(changed, encoding="utf-8")
    assert _probe() == "2 2"
    assert _probe(table) == "1 1"
