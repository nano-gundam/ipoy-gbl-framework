"""Tests for metrics.futures_depth on a synthetic combined dataset."""
from __future__ import annotations

import pandas as pd
import pytest

from metrics.futures_depth import ROBUST_COLUMNS, TERM_COLUMNS, build, lead_bucket

DATES = [f"2026-09-{d:02d}" for d in range(1, 11)]          # ten common trade dates


def obs(date, area, label, start, volume, maturity="Year", venue="EEX", price=80.0, common=True):
    return {"venue": venue, "trade_date": date, "futures_area": area, "maturity_type": maturity,
            "delivery_label": label, "delivery_start": start, "volume_mwh": volume,
            "settlement_price": price, "in_common_window": common}


def frame(rows):
    base = [obs(d, "DE", "Cal-2027", "2027-01-01", 0.0) for d in DATES]      # all ten dates present
    return pd.DataFrame(base + rows)


def test_buckets_edges():
    b = lead_bucket(pd.Series([0.0, 2.99, 3.0, 11.99, 12.0, 30.0, -1.0]))
    assert list(b) == ["<3M", "<3M", "3-12M", "3-12M", ">12M", ">12M", "<3M"]


def test_term_structure_per_view():
    rows = [obs(DATES[0], "SE3", "Cal-2027", "2027-01-01", 100.0),
            obs(DATES[0], "SE3", "Cal-2028", "2028-01-01", 300.0, venue="EURONEXT"),
            obs(DATES[1], "SE3", "Oct-2026", "2026-10-01", 100.0, maturity="Month")]
    t = build(frame(rows))["term"]
    assert list(t.columns) == TERM_COLUMNS
    y = t[(t.futures_area == "SE3") & (t.maturity_type == "Year")].set_index(["venues", "lead_bucket"])
    assert y.loc[("EEX", ">12M"), "volume_mwh"] == 0
    assert y.loc[("EEX+Euronext", ">12M"), "share_of_volume"] == pytest.approx(0.75)
    assert y.loc[("EEX+Euronext", ">12M"), "max_lead_months_traded"] == pytest.approx(16.0, abs=0.1)


def test_robustness_null_is_no_trade_and_venues_add_up():
    rows = [obs(d, "SE3", "Cal-2027", "2027-01-01", None) for d in DATES]
    rows[0]["volume_mwh"] = 900.0
    rows += [obs(DATES[5], "SE3", "Cal-2027", "2027-01-01", 100.0, venue="EURONEXT")]
    rows += [obs("2026-09-20", "SE3", "Cal-2027", "2027-01-01", 5000.0, venue="EEX", common=False)]
    r = build(frame(rows))["robust"].set_index(["venues", "futures_area", "maturity_type"])
    assert list(r.reset_index().columns) == ROBUST_COLUMNS
    eex, both = r.loc[("EEX", "SE3", "Year")], r.loc[("EEX+Euronext", "SE3", "Year")]
    assert (eex.trade_dates, eex.days_traded, eex.total_mwh) == (10, 1, 900.0)     # outside-window row ignored
    assert (both.days_traded, both.total_mwh) == (2, 1000.0)
    assert both.max_day_share == pytest.approx(0.9)
    assert both.euronext_share_of_volume == pytest.approx(0.1)
    assert eex.share_settlements_untraded == pytest.approx(0.9)
