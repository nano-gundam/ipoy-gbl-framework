"""metrics.gate2_periods: the vectorised period table agrees with the monthly reference code."""
import numpy as np
import pandas as pd
import pytest

from metrics import gate2_monthly, gate2_periods
from metrics.gate2 import SCREEN_DIR

COLS = ["expected_hours", "coverage_price_pct", "price_mean_eur_mwh", "capture_rate_wind_onshore",
        "capture_rate_nonneg_wind_onshore", "energy_wind_onshore_gwh", "neg_time_share_pct",
        "spread_4h_eur_mwh", "n_spread_days", "flag_low_coverage_wind", "flag_low_baseload"]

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
