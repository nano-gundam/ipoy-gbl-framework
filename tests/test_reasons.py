"""The plain-English reason columns of the Gate 2 and liquidity verdict files."""
import numpy as np
import pandas as pd
import pytest

from metrics.compare_outputs import differences
from metrics.futures_liquidity import liquidity_reason, market_verdict, score_ratio
from metrics.gate2_monthly import gate2_reason
from metrics.thresholds import pct_text


def _row(indicator, window, score, share, n=12, flag=False, own=np.nan):
    return {"indicator": indicator, "window": window, "score": score, "n_months": n,
            "share_at_least_as_good": share, "flag_falling_trend": flag, "own_trend_pts_per_year": own}


@pytest.mark.parametrize("share, cut, text", [
    (0.55, 0.60, "55%"),
    (0.597, 0.60, "59.7%"),       # would round to the cut-off: one decimal
    (0.5999, 0.60, "59.9%"),      # rounded down, never up to the cut-off
    (0.60, 0.60, "60%"),
    (0.002, 0.5, "under 1%"),     # some trading is not none
    (0.0, 0.5, "0%"),
    (3.5007, 1.0, "350%"),
])
def test_percent_text(share, cut, text):
    assert pct_text(share, cut) == text


def test_gate2_pass_reason_and_trend_note():
    g = pd.DataFrame([
        _row("capture_rate", "recent", "2", 0.92),
        _row("capture_rate", "historical", "2", 0.67, n=94, flag=True, own=-3.14),
        _row("spread_4h", "recent", "1", 0.5),
        _row("spread_4h", "historical", "2", 0.7)])
    assert gate2_reason(g) == (
        "Capture rate scores 2 in both windows (recent 92%, historical 67% of months at least as good"
        " as SE3); spread has no score 0; note: own capture rate trend -3.1 points a year, flagged,"
        " reported only")


def test_gate2_conditional_reason_lists_every_cause():
    g = pd.DataFrame([
        _row("capture_rate", "recent", "1", 0.55),
        _row("capture_rate", "historical", "ND", 0.7, n=40),
        _row("spread_4h", "recent", "0", 0.3),
        _row("spread_4h", "historical", "1", 0.5)])   # spread 1 is not a cause
    assert gate2_reason(g) == (
        "Capture rate recent scores 1: 55% of months at least as good as SE3, needs 60% for 2; "
        "capture rate historical ND: 40 valid months, needs 48; "
        "spread recent scores 0: 30% of months at least as good as SE3, needs 40% for 1")


def _liquidity(ratios, ref="SE3"):
    scores = {m: score_ratio(r) for m, r in ratios.items()}
    return liquidity_reason(ratios, scores, market_verdict(scores), ref)


def test_liquidity_reasons():
    assert _liquidity({"Month": 1.2, "Quarter": 1.0, "Year": 3.0}) == \
        "Month, Quarter and Year volumes all at least 100% of SE3 zonal"
    assert _liquidity({"Month": 0.0284, "Quarter": 0.0265, "Year": 0.002}, "NORDIC") == \
        "Year and Quarter both score 0: Year volume under 1% of Nordic system, Quarter 3%, needs 50%"
    assert _liquidity({"Month": 0.7, "Quarter": 1.5, "Year": np.nan}, "NORDIC") == \
        "Month scores 1: volume 70% of Nordic system, needs 100% for 2; Year ND: not measured"
    assert _liquidity({"Month": 3.5, "Quarter": 2.6, "Year": 0.0159}) == \
        "Year scores 0: volume 2% of SE3 zonal, needs 50% for 1"


def test_rerun_check_allows_rounding_noise_only():
    old = pd.DataFrame({"zone": ["ES"], "trend": [3.8651253043338065]})
    assert differences(old, old.assign(trend=3.8651253043338136)) == []          # 7e-15
    assert differences(old, old.assign(trend=3.8651)) != []                       # a real change
    assert differences(old, old.assign(zone="NL")) != []
    assert differences(old, old.assign(reason="x"), ["reason"]) == []
    assert differences(old, old.assign(reason="x")) != []                        # column not expected


def test_rerun_check_reads_two_empty_text_cells_as_equal():
    old = pd.DataFrame({"zone": ["SE3", "NL"], "notes": ["also on Euronext", None]})
    assert differences(old, old.copy()) == []
    assert differences(old, old.assign(notes=["also on Euronext", "x"])) != []
