"""True yearly Gate 2 values: over all the year's hours, monthly rules applied to the year."""
import numpy as np
import pandas as pd
import pytest

from harmonise.clock import MARKET_TZ
from metrics.gate2 import capture
from metrics.gate2_monthly import zone_months, zone_years


def _frames(start: str, end: str, missing_hours: int = 0):
    """Hourly and native frames from local ``start`` to local ``end`` (exclusive)."""
    a, b = (pd.Timestamp(t, tz=MARKET_TZ).tz_convert("UTC") for t in (start, end))
    idx = pd.date_range(a, b, freq="h", inclusive="left")
    i = np.arange(len(idx))
    local_month = idx.tz_convert(MARKET_TZ).month
    price = pd.Series(np.where(local_month <= 6, 80.0, 20.0) + 15 * np.sin(i / 3), index=idx)
    wind = pd.Series(np.where(local_month <= 6, 50.0, 300.0) + 40 * np.cos(i / 5), index=idx)
    if missing_hours:
        price.iloc[:missing_hours] = np.nan
    hourly = pd.DataFrame({"price_eur_mwh": price, "gen_wind_onshore_mw": wind})
    native = pd.DataFrame({"price_eur_mwh": price, "mtu_minutes": 60}, index=idx)
    return hourly, native


def test_year_is_computed_over_all_hours_not_the_mean_of_months():
    hourly, native = _frames("2025-01-01", "2026-01-01")
    year = zone_years(hourly, native, "ES", "2025-12").iloc[0]
    whole = capture(hourly["price_eur_mwh"], hourly["gen_wind_onshore_mw"])["capture_rate"]
    months = zone_months(hourly, native, "ES")["capture_rate_wind_onshore"].mean()
    assert year["capture_rate_wind_onshore"] == pytest.approx(whole, abs=1e-12)
    assert abs(year["capture_rate_wind_onshore"] - months) > 0.05      # the two differ here
    assert year["price_mean_eur_mwh"] == pytest.approx(hourly["price_eur_mwh"].mean())
    assert not year["part_year"] and (year["first_month"], year["last_month"]) == ("2025-01", "2025-12")


@pytest.mark.parametrize("missing, valid", [(8760 - 8585, True), (8760 - 8584, False)])
def test_98_percent_rule_applies_to_the_year(missing, valid):
    hourly, native = _frames("2025-01-01", "2026-01-01", missing_hours=missing)
    year = zone_years(hourly, native, "ES", "2025-12").iloc[0]
    assert year["expected_hours"] == 8760
    assert np.isnan(year["capture_rate_wind_onshore"]) is not valid
    assert np.isnan(year["price_mean_eur_mwh"]) is not valid


def test_last_year_stops_at_the_last_complete_month_and_is_a_part_year():
    hourly, native = _frames("2025-01-01", "2027-01-01")               # the grid runs to year end
    years = zone_years(hourly, native, "ES", "2026-11").set_index("year")
    assert list(years.index) == [2025, 2026]
    last = years.loc[2026]
    assert last["part_year"] and (last["first_month"], last["last_month"]) == ("2026-01", "2026-11")
    assert last["expected_hours"] == 8016                              # 8760 less December's 744
    assert last["n_spread_days"] == 334
    assert not years.loc[2025, "part_year"]
