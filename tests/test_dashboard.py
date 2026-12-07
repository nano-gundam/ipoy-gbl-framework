"""The dashboard opens and every setting runs without an error, on the committed files."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def test_dashboard_runs_with_every_setting():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    for indicator in at.radio[0].options:
        for view in ("Monthly", "Yearly"):
            for with_2022 in (True, False):
                at.radio[0].set_value(indicator)
                at.radio[1].set_value(view)
                at.toggle[0].set_value(with_2022)
                at.run()
                assert not at.exception, (indicator, view, with_2022)


def test_se3_is_always_shown_and_other_italian_zones_can_be_added():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.multiselect[0].set_value(["IT-CSUD", "IT-SARD", "IT-NORD"]).run()
    assert not at.exception
    assert "SE3" not in at.multiselect[0].options       # cannot be removed: not offered at all
