"""The dashboard opens and every setting runs without an error, on the committed files."""
import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def test_dashboard_runs_with_every_setting():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    radio = lambda label: next(r for r in at.radio if r.label == label)
    for indicator in radio("Indicator").options:
        for view in ("Monthly", "Yearly"):
            for with_2022 in (True, False):
                radio("Indicator").set_value(indicator)
                radio("Time step").set_value(view)
                at.toggle[0].set_value(with_2022)
                at.run()
                assert not at.exception, (indicator, view, with_2022)


def test_se3_is_always_shown_and_other_italian_zones_can_be_added():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.multiselect[0].set_value(["IT-CSUD", "IT-SARD", "IT-NORD"]).run()
    assert not at.exception
    assert "SE3" not in at.multiselect[0].options       # cannot be removed: not offered at all


def test_liquidity_verdicts_and_ratios_cover_every_reference_and_lt():
    at = AppTest.from_file(APP, default_timeout=60).run()
    titles = [m.value for m in at.markdown if m.value.startswith("**Against ")]
    assert titles == ["**Against EEX SE3 zonal**", "**Against EEX Nordic system**",
                      "**Against Euronext SE3 EPAD**", "**Against Euronext Nordic system**"]
    ref = next(r for r in at.radio if r.label == "SE3 reference")
    for option in ref.options:
        ref.set_value(option)
        at.run()
        assert not at.exception, option
        ratios = at.table[-2].value                     # the ratio table; the threshold table is last
        assert "LT" in ratios.index and "ND" not in set(ratios.loc["LT"])


def test_volume_chart_is_eex_only_by_default_and_adds_euronext_on_the_same_dates():
    def bars(at):
        fig = next(json.loads(c.proto.spec) for c in at.get("plotly_chart")
                   if json.loads(c.proto.spec)["data"][0]["name"] == "Month")
        return fig["data"][0]["x"]
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not any("Euronext" in x for x in bars(at)) and "LT" not in bars(at)
    next(t for t in at.toggle if t.label.startswith("Add Euronext")).set_value(True)
    at.run()
    assert not at.exception
    assert {"SE3 (EEX)", "SE3 (Euronext)", "Nordic system (EEX)", "Nordic system (Euronext)",
            "LT (Euronext)", "DE"} <= set(bars(at))
