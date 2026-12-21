"""metrics.gate2_periods: the vectorised period table agrees with the monthly reference code."""
import numpy as np
import pandas as pd
import pytest

from metrics import gate2_monthly, gate2_periods
from metrics.gate2 import SCREEN_DIR

COLS = ["expected_hours", "coverage_price_pct", "price_mean_eur_mwh", "capture_rate_wind_onshore",
        "capture_rate_nonneg_wind_onshore", "energy_wind_onshore_gwh", "neg_time_share_pct",
        "spread_4h_eur_mwh", "n_spread_days", "flag_low_coverage_wind", "flag_low_baseload",
        "coverage_wind_pct"] + [f"{c}_low_coverage" for c in gate2_monthly.WIND_COLUMNS]

needs_screen = pytest.mark.skipif(not (SCREEN_DIR / "hourly" / "SE3.parquet").exists(),
                                  reason="screen dataset not built")


@needs_screen
@pytest.mark.parametrize("zone", ["SE3", "ES", "IT-CALA"])
def test_monthly_matches_reference(zone):
    h, n = gate2_monthly.load_zone(zone)
    ref = gate2_monthly.zone_months(h, n, zone).set_index("month")
    new = gate2_periods.zone_periods(h, n, zone, "M").set_index("period")
    new = new.loc[ref.index]
    for c in COLS:
        a, b = ref[c].to_numpy(dtype=float), new[c].to_numpy(dtype=float)
        assert np.allclose(a, b, rtol=0, atol=1e-6, equal_nan=True), c


@needs_screen
def test_days_and_weeks_are_whole_and_ordered():
    h, n = gate2_monthly.load_zone("SE3")
    for freq, hours in [("D", {23, 24, 25}), ("W", {167, 168, 169})]:
        t = gate2_periods.zone_periods(h, n, "SE3", freq)
        assert t["period"].is_unique and t["date"].is_monotonic_increasing
        assert set(t["expected_hours"]) <= hours


def test_last_complete_period():
    idx = pd.date_range("2026-11-01", "2026-11-30 22:00", freq="h", tz="UTC")   # to 30 Nov 23:00 CET
    h = pd.DataFrame({"price_eur_mwh": 1.0}, index=idx)
    assert gate2_periods.last_complete_period(h, "M") == "2026-11"
    assert gate2_periods.last_complete_period(h, "D") == "2026-11-30"
    assert gate2_periods.last_complete_period(h, "W") == "2026-11-23/2026-11-29"   # 30 Nov is a Monday: last full week ends Sun 29


def _month(missing_wind_hours: int) -> dict:
    """period_values of a 720-hour month at 50 EUR/MWh (100 in the first half) with flat 10 MW wind,
    the wind missing for the last ``missing_wind_hours`` hours."""
    idx = pd.date_range("2025-04-01", periods=720, freq="h", tz="UTC")
    price = pd.Series(np.where(np.arange(720) < 360, 100.0, 50.0), index=idx)
    gen = pd.Series(10.0, index=idx)
    gen.iloc[720 - missing_wind_hours:] = np.nan
    h = pd.DataFrame({"price_eur_mwh": price, "gen_wind_onshore_mw": gen})
    n = pd.DataFrame({"price_eur_mwh": price, "mtu_minutes": 60}, index=idx)
    return gate2_monthly.period_values(h, n, pd.Series([1.0] * 30), 30)


def test_low_coverage_twin_holds_the_value_over_the_hours_with_data():
    v = _month(36)                       # 95 %: fails the 98 % rule, above the 90 % floor
    assert v["flag_low_coverage_wind"] and np.isnan(v["capture_rate_wind_onshore"])
    assert v["coverage_wind_pct"] == pytest.approx(95.0)
    assert v["energy_wind_onshore_gwh_low_coverage"] == pytest.approx(684 * 10 / 1000)
    assert v["capture_rate_wind_onshore_low_coverage"] == pytest.approx(1.0)   # flat wind = baseload
    assert v["price_mean_eur_mwh"] == pytest.approx(75.0)                      # price columns unaffected


def test_low_coverage_twin_empty_when_valid_or_below_the_floor():
    ok = _month(0)
    assert not ok["flag_low_coverage_wind"]
    assert all(np.isnan(ok[f"{c}_low_coverage"]) for c in gate2_monthly.WIND_COLUMNS)
    thin = _month(100)                   # 86 %: below the floor, nothing shown
    assert all(np.isnan(thin[f"{c}_low_coverage"]) for c in gate2_monthly.WIND_COLUMNS)
