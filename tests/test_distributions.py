"""Tests for metrics.distributions; the SE3 medians were calculated on 30 Dec 2026 with separate code."""
from itertools import pairwise

import numpy as np
import pandas as pd
import pytest

from metrics import distributions
from metrics.distributions import (
    MONTHLY_FILE,
    VALUES,
    figure_together,
    lag_correlation,
    load,
    missing_months,
    monthly_spread,
    monthly_values,
    relative_wind,
    run_lengths,
    summary,
    update_table,
    without_crisis,
)


@pytest.fixture(scope="module")
def se3():
    return monthly_values("SE3", load("SE3")[1])


def test_hourly_spread_equals_gate2_before_october_2025(se3):
    gate2 = pd.read_csv(MONTHLY_FILE).query("zone == 'SE3' and month < '2025-10'")
    assert len(gate2) == 81
    np.testing.assert_allclose(se3["spread"].iloc[:81], gate2["spread_4h_eur_mwh"], atol=1e-6)


def test_quarter_hours_are_averaged_to_hours():
    index = pd.date_range("2026-01-01", "2026-02-01", freq="15min", tz="Europe/Stockholm",
                          inclusive="left").tz_convert("UTC")
    hour = index.tz_convert("Europe/Stockholm").hour
    price = np.where(hour < 4, 10.0, np.where(hour >= 20, 50.0, 30.0))
    price += np.tile([-30.0, 30.0, -30.0, 30.0], len(index) // 4)
    native = pd.DataFrame({"price_eur_mwh": price, "mtu_minutes": 15}, index=index)
    assert monthly_spread(native).tolist() == pytest.approx([40.0])


def year_of_wind(months=12):
    period = pd.period_range("2023-01", periods=12, freq="M")
    hours = pd.Series(period.days_in_month * 24, index=period)
    gwh = hours * 0.5
    gwh.iloc[months:] = np.nan
    return gwh, hours


def test_constant_wind_power_is_one_in_every_month():
    assert relative_wind(*year_of_wind()).tolist() == pytest.approx([1.0] * 12)


def test_year_with_ten_valid_months_has_no_relative_wind():
    assert relative_wind(*year_of_wind(11)).notna().sum() == 11
    assert relative_wind(*year_of_wind(10)).isna().all()


def test_unfinished_year_uses_the_latest_twelve_months():
    period = pd.period_range("2025-01", "2026-11", freq="M")
    hours = pd.Series(period.days_in_month * 24, index=period)
    gwh = hours * 0.5
    gwh["2025-12"] *= 3
    base = gwh["2025-12":].sum() / hours["2025-12":].sum()
    assert relative_wind(gwh, hours)["2026-03"] == pytest.approx(0.5 / base)


def test_removing_2022_removes_twelve_months(se3):
    assert len(se3) - len(without_crisis(se3)) == 12


def test_days_in_a_row():
    flags = pd.Series([True, True, False, True], index=pd.date_range("2024-01-01", periods=4))
    assert run_lengths(flags).tolist() == [2, 1]


def test_nothing_is_joined_across_a_gap():
    before, after = [1.0, 3.0, 2.0, 5.0], [40.0, 10.0, 30.0, 20.0]
    daily = pd.Series(before + after, index=[*pd.date_range("2021-12-28", periods=4),
                                             *pd.date_range("2023-01-01", periods=4)])
    pairs = [*pairwise(before), *pairwise(after)]
    assert lag_correlation(daily, [1])[1] == pytest.approx(np.corrcoef(np.transpose(pairs))[0, 1])
    assert run_lengths(daily > 0).tolist() == [4, 4]


def test_missing_months_are_named():
    index = pd.period_range("2019-01", "2021-06", freq="M")
    monthly = pd.DataFrame(1.0, index=index, columns=VALUES)
    assert missing_months(monthly) == ""
    monthly.loc["2019-01":"2019-12", ["capture", "wind_gwh"]] = np.nan
    monthly.loc[["2020-03", "2021-05", "2021-06"], "spread"] = np.nan
    assert missing_months(monthly).splitlines() == [
        "No data in 2019-01 to 2019-12: Capture rate, price ≥ 0 · Wind output",
        "No data in 2020-03, 2021-05 to 2021-06: Battery 4-hour spread"]


def test_every_month_is_inside_the_price_and_wind_panel(monkeypatch):
    index = pd.period_range("2022-01", "2023-12", freq="M")
    monthly = pd.DataFrame(np.random.default_rng(0).random((24, 6)), index=index, columns=VALUES)
    link = pd.Series(np.linspace(-0.9, 0.6, 24), index=index)
    drawn = []
    monkeypatch.setattr(distributions, "save", lambda fig, *_: drawn.append(fig))
    figure_together("test", monthly, link)
    low, high = drawn[0].axes[0].get_ylim()
    distributions.plt.close(drawn[0])
    assert low < link.min() and high > link.max()


def test_update_table_keeps_other_zones(tmp_path):
    path = tmp_path / "t.csv"
    for zone, x in (("SE3", 1), ("NL", 2), ("SE3", 3)):
        update_table(path, zone, pd.DataFrame({"x": [x]}))
    assert dict(pd.read_csv(path).to_numpy()) == {"NL": 2, "SE3": 3}


SE3_MEDIANS = {  # all, without 2022, 2019-2021, 2024-2026, decimals
    "price": (47.56, 43.55, 36.09, 50.54, 2),
    "capture": (0.835, 0.841, 0.909, 0.818, 3),
    "capture_all": (0.796, 0.820, 0.909, 0.752, 3),
    "wind_gwh": (737.6, 737.9, 609.5, 845.7, 1),
    "wind_rel": (0.984, 0.985, 1.002, 0.984, 3),
    "spread": (46.37, 43.07, 20.41, 63.42, 2),
}


@pytest.mark.parametrize("value", SE3_MEDIANS)
def test_se3_medians(se3, value):
    *expected, digits = SE3_MEDIANS[value]
    table = summary(se3).query("value == @value")
    assert table["n"].tolist() == [95, 83, 36, 35]
    assert table["median"].tolist() == pytest.approx(expected, abs=0.51 * 10**-digits)
