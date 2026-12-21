"""Tests for metrics.futures_combined: lots -> MWh, area mapping, common trade dates."""
from __future__ import annotations

import pandas as pd
import pytest

from metrics.futures_combined import COLUMNS, build, delivery_hours


def test_delivery_hours_follow_dst():
    h = delivery_hours(pd.Series(["2026-10-01", "2026-03-01", "2027-01-01", "2028-01-01"]),
                       pd.Series(["2026-10-31", "2026-03-31", "2027-12-31", "2028-12-31"]))
    assert list(h) == [745, 743, 8760, 8784]


def _eex(date, area="SE3", vol=None):
    return {"trade_date": date, "futures_area": area, "zone_kind": "system" if area == "NORDIC" else "zonal",
            "maturity_type": "Year", "delivery_label": "Cal-2027", "delivery_start": "2027-01-01",
            "delivery_end": "2027-12-31", "volume_mwh": vol, "volume_lots": None, "settlement_price": 70.0}


def _eu(date, area, lots, kind="epad", stamp="17:30"):
    return {"source": "EURONEXT", "trade_date": date, "futures_area": area, "zone_kind": kind, "product": "Base",
            "maturity_type": "Year", "delivery_label": "Cal-2027", "delivery_start": "2027-01-01",
            "delivery_end": "2027-12-31", "volume_lots": lots, "settlement_price": 5.0,
            "source_timestamp": f"{date} {stamp}", "retrieved_at_utc": f"{date}T18:00:00+00:00",
            "contract_code": "STBY"}


def test_lots_to_mwh_mapping_and_common_window(monkeypatch):
    import metrics.futures_combined as fc
    monkeypatch.setattr(fc, "euronext_final", lambda eu, last: eu[eu["trade_date"] <= last])
    eex = pd.DataFrame([_eex("2026-10-01", vol=8760.0), _eex("2026-10-02")])
    eu = pd.DataFrame([_eu("2026-10-01", "SE3", 2.0), _eu("2026-10-01", "NO1", 5.0),
                       _eu("2026-10-01", "NORDIC", 1.0, kind="system")])
    res = build(eex, eu)
    o = res["obs"]
    assert list(o.columns) == COLUMNS
    assert set(o.loc[o.venue == "EURONEXT", "futures_area"]) == {"SE3", "NORDIC"}     # NO1 not a screen area
    se3 = o[(o.venue == "EURONEXT") & (o.futures_area == "SE3")].iloc[0]
    assert se3.volume_mwh == pytest.approx(2 * 8760) and se3.contract_kind == "epad"
    assert o.loc[o.venue == "EEX", "volume_mwh"].tolist() == [8760.0, 0.0]          # null -> no trade
    cov = res["coverage"].set_index("trade_date")
    assert bool(cov.loc["2026-10-01", "in_common_window"]) and not bool(cov.loc["2026-10-02", "in_common_window"])
