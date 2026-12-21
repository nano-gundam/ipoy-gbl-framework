"""Tests for metrics.futures_churn, on synthetic load and volume so no data files are needed."""
from __future__ import annotations

import pandas as pd
import pytest

from metrics.futures_churn import ALL, COLUMNS, LOAD_ZONES, build, window_energy

FIRST, LAST = "2026-08-06", "2026-08-07"          # two calendar days = 48 market hours


def flat_load(mw: float, freq: str = "h") -> pd.Series:
    idx = pd.date_range("2026-08-01", "2026-08-10", freq=freq, tz="UTC", inclusive="left")
    return pd.Series(mw, index=idx)


def obs(area, product, mwh, venue="EEX", date=FIRST):
    return {"venue": venue, "trade_date": date, "futures_area": area, "maturity_type": product,
            "volume_mwh": mwh, "in_common_window": True}


def coverage(eex_only=()):
    dates = [FIRST, LAST, *eex_only]
    return pd.DataFrame({"trade_date": dates, "eex": True,
                         "in_common_window": [d not in eex_only for d in dates]}).sort_values("trade_date")


def test_window_energy_counts_market_days():
    mwh, hours, missing = window_energy(flat_load(100.0), FIRST, LAST)
    assert (hours, missing) == (48, 0)
    assert mwh == pytest.approx(4800.0)


def test_quarter_hour_load_is_averaged_not_summed():
    mwh, _, _ = window_energy(flat_load(100.0, "15min"), FIRST, LAST)
    assert mwh == pytest.approx(4800.0)


def test_missing_hours_are_filled_with_the_mean_and_counted():
    s = flat_load(100.0)
    s = s.drop(s.index[(s.index >= "2026-08-06T10:00Z") & (s.index < "2026-08-06T12:00Z")])
    mwh, hours, missing = window_energy(s, FIRST, LAST)
    assert (hours, missing, mwh) == (48, 2, pytest.approx(4800.0))


def test_churn_views_shares_and_ratios_to_se3():
    data = pd.DataFrame([obs("DE", "Month", 4800.0), obs("DE", "Year", 9600.0),
                         obs("SE3", "Month", 48.0), obs("SE3", "Year", 48.0),
                         obs("SE3", "Year", 432.0, venue="EURONEXT"),
                         obs("NORDIC", "Month", 480.0), obs("NORDIC", "Year", 480.0)])
    out = build(data, coverage(), loader=lambda kind, zone, years: flat_load(100.0))
    assert list(out.columns) == COLUMNS
    de = out[(out.venues == "EEX") & (out.futures_area == "DE")].set_index("maturity_type")
    assert de.loc["Month", "churn"] == pytest.approx(1.0)
    assert de.loc[ALL, "churn"] == pytest.approx(3.0)
    assert de.loc["Year", "share_of_area_volume"] == pytest.approx(2 / 3)
    assert de.loc["Month", "churn_ratio_to_se3_zonal"] == pytest.approx(100.0)
    se3 = out[out.futures_area == "SE3"].set_index(["venues", "maturity_type"])
    assert se3.loc[("EEX", "Year"), "churn"] == pytest.approx(0.01)
    assert se3.loc[("EEX+Euronext", "Year"), "churn"] == pytest.approx(0.1)
    assert se3.loc[("EEX+Euronext", "Year"), "euronext_share_of_volume"] == pytest.approx(0.9)


def test_load_scaled_by_common_share_of_trade_dates():
    """A third EEX date with no Euronext reading: volume and consumption both cover 2/3 of it."""
    cov = pd.DataFrame({"trade_date": [FIRST, LAST, "2026-08-08"], "eex": True,
                        "in_common_window": [True, False, True]})       # middle date: EEX only
    data = pd.DataFrame([obs("DE", "Year", 4800.0)])
    out = build(data, cov, loader=lambda k, z, y: flat_load(100.0))
    row = out[(out.venues == "EEX") & (out.maturity_type == "Year")].iloc[0]
    assert row.eex_trade_dates_in_span == 3 and row.common_trade_dates == 2
    assert row.load_mwh_span == pytest.approx(7200.0)                    # three calendar days
    assert row.load_mwh == pytest.approx(7200.0 * 2 / 3)


def test_multi_zone_area_sums_zone_loads():
    data = pd.DataFrame([obs("IT", "Year", 4800.0 * 7)])
    out = build(data, coverage(), loader=lambda kind, zone, years: flat_load(100.0))
    assert out.loc[(out.venues == "EEX") & (out.maturity_type == "Year"), "churn"].iloc[0] == pytest.approx(1.0)
    assert len(LOAD_ZONES["IT"][1]) == 7
