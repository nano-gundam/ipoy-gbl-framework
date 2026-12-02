"""Gate 2 verdict rules (metric-dictionary-v1 sections 2-4), with known answers.

The return checks reuse the appendix of strike-rule-v0 (GBL Explained example year:
P = 50, CR = 0.85, V = 100,000 MWh, so the PPA payment is 4,250,000 EUR).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.gate2_verdict import (
    BENCHMARK,
    backtest_returns,
    country_table,
    gate_verdict,
    gbl_return,
    score_points,
    score_ratio,
    score_zones,
    zone_indicators,
)

TOL = 1e-6
PPA_PAYMENT = 100_000 * 42.5


# --------------------------------------------------------------------------- #
# Back-test return
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("share", [0.30, 0.40, 0.50])
def test_zero_margin_identity(share):
    assert gbl_return(50, 0.85, 50, 0.85, share) == pytest.approx(0.0, abs=TOL)


@pytest.mark.parametrize("share, pnl", [(0.30, 275_000), (0.40, 225_000), (0.50, 175_000)])
def test_prices_up_ten_percent(share, pnl):
    assert gbl_return(50, 0.85, 55, 0.85, share) == pytest.approx(pnl / PPA_PAYMENT, abs=TOL)


@pytest.mark.parametrize("share", [0.30, 0.40, 0.50])
def test_capture_rate_fall_hits_every_share_equally(share):
    assert gbl_return(50, 0.85, 50, 0.80, share) == pytest.approx(-250_000 / PPA_PAYMENT, abs=TOL)


def test_missing_input_and_low_ppa_price_give_nan():
    assert np.isnan(gbl_return(np.nan, 0.85, 50, 0.85))
    assert np.isnan(gbl_return(5.0, 0.9, 20, 0.9))  # P_PPA = 4.5 < 5 EUR/MWh guard


def test_backtest_drops_contract_year_after_a_gap():
    rows = pd.DataFrame({"price_mean_eur_mwh": [50, 55, np.nan, 60, 60, 60, 60],
                         "capture_rate_nonneg_wind_onshore_ratio": [0.85] * 7},
                        index=range(2019, 2026))
    r = backtest_returns(rows)
    assert np.isnan(r[2021]) and np.isnan(r[2022])  # both touch the missing 2021
    assert r.notna().sum() == 4


# --------------------------------------------------------------------------- #
# Scores and verdicts
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("gap, score", [(3.0, "2"), (0.0, "2"), (-2.0, "2"), (-2.01, "1"),
                                        (-5.0, "1"), (-5.01, "0"), (np.nan, "ND")])
def test_score_points_boundaries(gap, score):
    assert score_points(gap) == score


@pytest.mark.parametrize("ratio, score", [(1.0, "2"), (0.99, "1"), (0.8, "1"),
                                          (0.79, "0"), (np.nan, "ND")])
def test_score_ratio_boundaries(ratio, score):
    assert score_ratio(ratio) == score


@pytest.mark.parametrize("scores, verdict", [
    ({"G2-01": "2", "G2-02": "2", "G2-03": "2"}, "PASS"),
    ({"G2-01": "2", "G2-02": "2", "G2-03": "ND"}, "PASS"),
    ({"G2-01": "2", "G2-02": "2", "G2-03": "0"}, "CONDITIONAL"),
    ({"G2-01": "1", "G2-02": "2", "G2-03": "2"}, "CONDITIONAL"),
    ({"G2-01": "2", "G2-02": "ND", "G2-03": "2"}, "CONDITIONAL"),
    ({"G2-01": "0", "G2-02": "2", "G2-03": "2"}, "FAIL"),
])
def test_gate_verdict(scores, verdict):
    assert gate_verdict(scores) == verdict


# --------------------------------------------------------------------------- #
# Whole pipeline on a synthetic screen
# --------------------------------------------------------------------------- #
def _zone(zone, cr_recent, cr_old, wind_gwh=1000.0, spread=50.0):
    years = range(2019, 2026)
    return pd.DataFrame({
        "zone": zone, "year": list(years),
        "price_mean_eur_mwh": [50, 40, 100, 200, 100, 80, 85],
        "capture_rate_nonneg_wind_onshore_ratio": [cr_old] * 4 + [cr_recent] * 3,
        "spread_4h_eur_mwh": spread, "energy_wind_onshore_gwh": wind_gwh,
        "neg_time_share_pct": 1.0,
    })


@pytest.fixture
def scored():
    screen = pd.concat([
        _zone(BENCHMARK, 0.88, 0.85),
        _zone("NL", 0.90, 0.90, spread=80),
        _zone("LT", 0.82, 0.95, spread=100),   # recent fail, full window passes
        _zone("PL", 0.70, 0.70),               # fails on both windows
        _zone("IT-SUD", 0.95, 0.95, wind_gwh=9000),
        _zone("IT-NORD", 0.60, 0.60, wind_gwh=400),
    ])
    ind = pd.DataFrame([zone_indicators(screen, z) for z in screen["zone"].unique()])
    return score_zones(ind).set_index("zone")


def test_benchmark_always_passes(scored):
    assert scored.loc[BENCHMARK, "gate2_verdict"] == "PASS"


def test_ko_not_robust_is_held_at_conditional(scored):
    assert scored.loc["LT", "flag_ko_not_robust_g2_01"]
    assert scored.loc["LT", "score_G2-01"] == "1"
    # the same capture fall also lands in the 2023 back-test year, so G2-02 can still bite:
    # the verdict is whatever the other indicators say, never a FAIL from G2-01 alone
    assert scored.loc["LT", "gate2_verdict"] == gate_verdict(
        {k: scored.loc["LT", f"score_{k}"] for k in ("G2-01", "G2-02", "G2-03")})


def test_robust_ko_fails(scored):
    assert scored.loc["PL", "score_G2-01"] == "0"
    assert scored.loc["PL", "gate2_verdict"] == "FAIL"


def test_italy_scored_on_zone_with_most_onshore_wind(scored):
    c = country_table(scored.reset_index()).set_index("country")
    assert c.loc["IT", "scored_zone"] == "IT-SUD"
    assert c.loc["IT", "gate2_verdict"] == scored.loc["IT-SUD", "gate2_verdict"]
    assert "IT-NORD=FAIL" in c.loc["IT", "rule"]
