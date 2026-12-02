"""Gate thresholds rule (docs/methods/gate-thresholds-v0.md) on a made-up table.

Four calibration markets (SE, FI, DK, DE) and three made-up candidates (AA, BB, CC).
Every expected number below is worked out by hand in section 6 of the method.
"""
from __future__ import annotations

import math

import pandas as pd
import pytest

from metrics.gate_thresholds import (
    ND,
    gate_verdict,
    ratings_check,
    ratings_report,
    score,
    score_table,
    set_threshold,
    verdicts,
)

CAL = ["SE", "FI", "DK", "DE"]
NAN = float("nan")

# market: capture_rate (higher), neg_time_pct (lower), volatility (band), spread_4h (higher)
TABLE = {
    "SE": (0.88, 2.0, 20.0, 50.0),
    "FI": (0.80, 4.0, 30.0, NAN),
    "DK": (0.85, 6.0, 35.0, 70.0),
    "DE": (0.90, 8.0, 40.0, 90.0),
    "AA": (0.82, 3.0, 25.0, 60.0),
    "BB": (0.78, 9.0, 44.0, NAN),
    "CC": (0.70, 12.0, 10.0, 45.0),
}
METRICS = ["capture_rate", "neg_time_pct", "volatility", "spread_4h"]

SPEC = pd.DataFrame(
    {
        "metric": METRICS,
        "gate": [2, 2, 2, 2],
        "direction": ["higher", "lower", "band", "higher"],
        "mandatory": [True, False, False, False],
        "ko": [True, False, False, False],
    }
)

RATINGS = pd.DataFrame({"market": CAL, "rating": [5, 2, 3, 4]})  # made up, higher = better


@pytest.fixture
def values() -> pd.DataFrame:
    rows = [(m, k, v) for m, vals in TABLE.items() for k, v in zip(METRICS, vals)]
    return pd.DataFrame(rows, columns=["market", "metric", "value"])


@pytest.fixture
def scored(values) -> pd.DataFrame:
    return score_table(values, SPEC, CAL)


def _score(scored, market, metric):
    return scored.loc[(scored.market == market) & (scored.metric == metric), "score"].item()


# --- thresholds -------------------------------------------------------------------------


def test_threshold_higher():
    t = set_threshold("capture_rate", pd.Series([0.88, 0.80, 0.85, 0.90]), "higher")
    assert t.pass_lo == pytest.approx(0.80)
    assert t.cond_lo == pytest.approx(0.76)  # delta = max(0.25*0.10, 0.05*0.80) = 0.04
    assert t.pass_hi is None and t.cond_hi is None


def test_threshold_lower():
    t = set_threshold("neg_time_pct", pd.Series([2.0, 4.0, 6.0, 8.0]), "lower")
    assert t.pass_hi == pytest.approx(8.0)
    assert t.cond_hi == pytest.approx(9.5)  # delta = max(0.25*6, 0.05*8) = 1.5


def test_threshold_band():
    t = set_threshold("volatility", pd.Series([20.0, 30.0, 35.0, 40.0]), "band")
    assert (t.pass_lo, t.pass_hi) == (20.0, 40.0)
    assert t.cond_lo == pytest.approx(15.0) and t.cond_hi == pytest.approx(45.0)


def test_floor_when_markets_equal():
    t = set_threshold("x", pd.Series([10.0, 10.0, 10.0, 10.0]), "higher")
    assert t.cond_lo == pytest.approx(9.5)  # spread 0, so the 5% floor sets the margin


def test_threshold_with_one_missing_calibration_value():
    t = set_threshold("spread_4h", pd.Series([50.0, NAN, 70.0, 90.0]), "higher")
    assert t.n_calibration == 3 and t.is_set
    assert t.cond_lo == pytest.approx(40.0)  # delta = max(0.25*40, 0.05*50) = 10


def test_too_few_calibration_values_gives_nd():
    t = set_threshold("x", pd.Series([1.0, NAN, NAN, 2.0]), "higher")
    assert not t.is_set
    assert score(5.0, t) == ND


def test_bad_direction_rejected():
    with pytest.raises(ValueError):
        set_threshold("x", pd.Series([1.0, 2.0, 3.0]), "sideways")


# --- scores -----------------------------------------------------------------------------

EXPECTED = {
    ("AA", "capture_rate"): 2,
    ("BB", "capture_rate"): 1,
    ("CC", "capture_rate"): 0,
    ("AA", "neg_time_pct"): 2,
    ("BB", "neg_time_pct"): 1,
    ("CC", "neg_time_pct"): 0,
    ("AA", "volatility"): 2,
    ("BB", "volatility"): 1,
    ("CC", "volatility"): 0,
    ("AA", "spread_4h"): 2,
    ("BB", "spread_4h"): ND,
    ("CC", "spread_4h"): 1,
    ("FI", "spread_4h"): ND,
}


@pytest.mark.parametrize("key,expected", EXPECTED.items(), ids=lambda x: str(x))
def test_scores(scored, key, expected):
    assert _score(scored, *key) == expected


def test_no_calibration_market_ever_fails(scored):
    cal = scored[scored.is_calibration]
    assert not (cal.score == 0).any()
    assert set(cal.score) <= {2, ND}


def test_exactly_on_threshold_passes_and_just_below_is_conditional():
    t = set_threshold("x", pd.Series([0.88, 0.80, 0.85, 0.90]), "higher")
    assert score(0.80, t) == 2
    assert score(0.76, t) == 1
    assert score(0.7599, t) == 0


def test_band_both_sides():
    t = set_threshold("v", pd.Series([20.0, 30.0, 35.0, 40.0]), "band")
    assert [score(x, t) for x in (14.9, 15.0, 19.0, 20.0, 40.0, 45.0, 45.1)] == [0, 1, 1, 2, 2, 1, 0]


def test_missing_value_is_nd_not_zero():
    t = set_threshold("x", pd.Series([1.0, 2.0, 3.0]), "higher")
    assert score(None, t) == ND
    assert score(math.nan, t) == ND


def test_missing_calibration_market_raises(values):
    with pytest.raises(ValueError):
        score_table(values, SPEC, CAL + ["NO"])


# --- gate verdicts ----------------------------------------------------------------------


def test_verdicts(scored):
    v = verdicts(scored).set_index("market")["verdict"].to_dict()
    assert v == {
        "AA": "PASS",
        "BB": "CONDITIONAL",  # mandatory capture_rate scores 1
        "CC": "FAIL",  # KO metric scores 0
        "SE": "PASS",
        "FI": "PASS",  # non-mandatory ND does not block a pass
        "DK": "PASS",
        "DE": "PASS",
    }


def _frame(scores, mandatory, ko):
    return pd.DataFrame({"score": scores, "mandatory": mandatory, "ko": ko})


def test_mandatory_zero_without_ko_is_conditional():
    assert gate_verdict(_frame([0, 2], [True, False], [False, False])) == "CONDITIONAL"


def test_mandatory_nd_is_conditional():
    assert gate_verdict(_frame([ND, 2], [True, False], [True, False])) == "CONDITIONAL"


def test_non_mandatory_zero_is_conditional():
    assert gate_verdict(_frame([2, 0], [True, False], [True, False])) == "CONDITIONAL"


def test_non_mandatory_one_still_passes():
    assert gate_verdict(_frame([2, 1], [True, False], [True, False])) == "PASS"


# --- Flower's ratings as the check ------------------------------------------------------


def test_ratings_agree_on_capture_rate():
    r = ratings_check(pd.Series([0.88, 0.80, 0.85, 0.90], index=CAL),
                      RATINGS.set_index("market")["rating"], "higher")
    assert r["result"] == "agree" and r["weakest"] == "FI"
    assert r["rho"] == pytest.approx(0.8)


def test_ratings_review_when_weakest_is_well_rated():
    # neg_time_pct: DE is weakest in the data (8%) but Flower rates DE 4 of 5
    r = ratings_check(pd.Series([2.0, 4.0, 6.0, 8.0], index=CAL),
                      RATINGS.set_index("market")["rating"], "lower")
    assert r["result"] == "review" and r["weakest"] == "DE"


def test_ratings_no_information_for_band_or_equal_ratings():
    v = pd.Series([1.0, 2.0, 3.0, 4.0], index=CAL)
    assert ratings_check(v, pd.Series([3, 3, 3, 3], index=CAL), "higher")["result"] == "no_information"
    assert ratings_check(v, RATINGS.set_index("market")["rating"], "band")["result"] == "no_information"


def test_ratings_report(values):
    rep = ratings_report(values, SPEC, CAL, RATINGS).set_index("metric")["result"].to_dict()
    assert rep == {
        "capture_rate": "agree",
        "neg_time_pct": "review",
        "volatility": "no_information",
        "spread_4h": "review",  # SE is weakest on spread (50) but rated 5
    }
