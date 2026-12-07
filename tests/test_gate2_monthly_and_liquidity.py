"""PW04-MV-01 draft rules: monthly Gate 2 comparison, crisis switch, futures liquidity."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.futures_liquidity import WINDOW, market_verdict, score_ratio, verdict_table
from metrics.gate2_monthly import (
    gate2_verdict,
    last_complete_month,
    margins,
    summarise,
    trend_pts_per_year,
    window_months,
)

TOL = 1e-9


def _months(start="2019-01", n=84):
    return [str(p) for p in pd.period_range(start, periods=n, freq="M")]


# --------------------------------------------------------------------------- #
# Monthly comparison
# --------------------------------------------------------------------------- #
def test_margin_is_percent_of_se3_same_month_and_zero_for_se3():
    monthly = pd.DataFrame({
        "zone": ["SE3", "ES", "SE3", "ES"], "month": ["2025-01", "2025-01", "2025-02", "2025-02"],
        "capture_rate_wind_onshore": [0.80, 0.88, 0.90, 0.81]})
    m = margins(monthly, "capture_rate_wind_onshore", "points").set_index(["zone", "month"])["margin_pct"]
    assert m[("ES", "2025-01")] == pytest.approx(10.0, abs=TOL)    # 0.88 / 0.80 - 1
    assert m[("ES", "2025-02")] == pytest.approx(-10.0, abs=TOL)   # 0.81 / 0.90 - 1
    assert m[("SE3", "2025-01")] == 0.0


def test_summary_shares_and_margins():
    g = pd.DataFrame({"month": _months(n=10),
                      "margin_pct": [10, 20, -1, -4, 5, 5, -10, 0, 3, 2]})
    s = summarise(g, tol=2.0, min_months=9)
    assert s["share_better"] == pytest.approx(0.6)               # 10, 20, 5, 5, 3, 2
    assert s["share_at_least_as_good"] == pytest.approx(0.8)     # adds -1 and 0
    assert s["mean_margin_when_better_pct"] == pytest.approx(45 / 6)
    assert s["mean_margin_when_worse_pct"] == pytest.approx(-5.0)  # -1, -4, -10
    assert s["score"] == "2"


@pytest.mark.parametrize("share_ok, score", [(6, "2"), (5, "1"), (4, "1"), (3, "0")])
def test_summary_score_boundaries(share_ok, score):
    g = pd.DataFrame({"month": _months(n=10), "margin_pct": [1.0] * share_ok + [-9.0] * (10 - share_ok)})
    assert summarise(g, tol=2.0, min_months=9)["score"] == score


def test_too_few_months_is_nd():
    g = pd.DataFrame({"month": _months(n=8), "margin_pct": [5.0] * 8})
    assert summarise(g, tol=2.0, min_months=9)["score"] == "ND"


def test_crisis_switch_removes_2022_and_recent_is_last_12():
    months = _months("2019-01", 84)
    hist_off = window_months(months, "historical", crisis_off=True)
    assert len(hist_off) == 72 and not any(m.startswith("2022") for m in hist_off)
    assert window_months(months, "recent", crisis_off=False) == months[-12:]


@pytest.mark.parametrize("last_price_utc, expected", [
    ("2026-12-02 22:00", "2026-11"),   # download on 3 Dec: December is not complete
    ("2026-11-30 22:00", "2026-11"),   # 23:00 CET on 30 Nov: last day of November is in
    ("2026-11-30 10:00", "2026-11"),   # part of the last day still counts as the day being in the data
    ("2026-11-29 22:00", "2026-10"),
    ("2025-12-31 22:00", "2025-12"),   # locked screen: ends 23:00 CET on 31 Dec
])
def test_last_complete_month_needs_the_months_last_local_day(last_price_utc, expected):
    idx = pd.date_range("2025-10-01", "2026-12-31 22:00", freq="h", tz="UTC")
    price = pd.Series(50.0, index=idx).where(idx <= pd.Timestamp(last_price_utc, tz="UTC"))
    assert last_complete_month(pd.DataFrame({"price_eur_mwh": price})) == expected


def test_trend_slope_points_per_year():
    months = _months("2019-01", 48)
    g = pd.DataFrame({"month": months, "margin_pct": [3.0 * i / 12 for i in range(48)]})
    assert trend_pts_per_year(g) == pytest.approx(3.0, abs=1e-9)


def test_gate2_never_fails_alone():
    assert gate2_verdict({"capture_rate_recent": "0", "capture_rate_historical": "0",
                          "spread_4h_recent": "0", "spread_4h_historical": "0"}) == "CONDITIONAL"
    assert gate2_verdict({"capture_rate_recent": "2", "capture_rate_historical": "2",
                          "spread_4h_recent": "1", "spread_4h_historical": "ND"}) == "PASS"


# --------------------------------------------------------------------------- #
# Futures liquidity
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("r, s", [(1.0, "2"), (0.99, "1"), (0.5, "1"), (0.49, "0"), (np.nan, "ND")])
def test_liquidity_ratio_score(r, s):
    assert score_ratio(r) == s


@pytest.mark.parametrize("scores, verdict", [
    ({"Month": "2", "Quarter": "2", "Year": "2"}, "PASS"),
    ({"Month": "2", "Quarter": "2", "Year": "0"}, "CONDITIONAL"),
    ({"Month": "2", "Quarter": "0", "Year": "0"}, "FAIL"),
    ({"Month": "ND", "Quarter": "ND", "Year": "ND"}, "CONDITIONAL"),
])
def test_liquidity_deal_breaker(scores, verdict):
    assert market_verdict(scores) == verdict


def _main(rows):
    """Window rows of the main liquidity table: (area, maturity, ratio to SE3 zonal)."""
    return pd.DataFrame([{"futures_area": a, "maturity_type": m, "ratio_to_se3_zonal": r,
                          "ratio_to_nordic_system": r, "period": WINDOW, "view": "all_listed",
                          "role": "screen"} for a, m, r in rows])


def test_not_listed_is_zero_and_no_futures_is_nd():
    t = verdict_table(_main([
        ("SE3", "Month", 1.0), ("SE3", "Quarter", 1.0), ("SE3", "Year", 1.0),
        ("PL", "Month", 1.5), ("PL", "Quarter", 0.1),                    # PL lists no Year
    ]))
    t = t[t["reference"] == "SE3"].set_index("futures_area")
    assert t.loc["SE3", "gate4_liquidity_verdict"] == "PASS"
    assert t.loc["PL", "score_month"] == "2"
    assert t.loc["PL", "score_quarter"] == "0" and t.loc["PL", "score_year"] == "0"
    assert t.loc["PL", "gate4_liquidity_verdict"] == "FAIL"
    assert t.loc["LT", "score_year"] == "ND" and t.loc["LT", "gate4_liquidity_verdict"] == "CONDITIONAL"


def test_own_trend_ignores_se3_and_crisis_switch_drops_2022():
    from metrics.gate2_monthly import own_trend
    months = _months("2019-01", 48)
    year = [int(m[:4]) for m in months]
    cr = [0.9 - 0.02 * i / 12 for i in range(48)]                 # falls 2 points a year
    monthly = pd.DataFrame({"zone": "LT", "month": months, "year": year, "capture_rate_wind_onshore": cr})
    assert own_trend(monthly, crisis_off=False)["LT"] == pytest.approx(-2.0, abs=1e-9)
    assert own_trend(monthly, crisis_off=True)["LT"] == pytest.approx(-2.0, abs=1e-9)
