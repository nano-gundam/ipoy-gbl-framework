"""The app/ screen opens every page without an error, on the committed files."""
import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
PAGES = ["views/portfolio.py", "views/country.py", "views/history.py", "views/sources.py",
         "views/verdicts.py", "views/liquidity.py", "views/thresholds.py"]


@pytest.mark.parametrize("page", PAGES)
def test_every_page_runs(page):
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=90).run()
    assert not at.exception
    at.switch_page(page).run()
    assert not at.exception, [e.message for e in at.exception]


def _history_traces(resolution: str) -> list[str]:
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=90).run()
    at.switch_page("views/history.py").run()
    [res] = [w for w in at.get("button_group") if w.label == "Resolution"]
    res.set_value(resolution).run()
    assert not at.exception, [e.message for e in at.exception]
    traces = json.loads(at.get("plotly_chart")[0].proto.spec)["data"]
    return [t["name"] for t in traces if t.get("name")]   # skip the unnamed hover helper (ui.sorted_hover)


@pytest.mark.parametrize("resolution", ["Day", "Week", "Month", "Year"])
def test_history_every_resolution(resolution):
    names = _history_traces(resolution)
    assert "SE3" in names
    kyos = [n for n in names if n.endswith("KYOS")]
    assert bool(kyos) == (resolution == "Month")      # KYOS is monthly: shown on months only


def test_history_marks_low_coverage_months():
    """ES April 2025 (Iberian blackout, 95 % of hours with wind) fails the 98 % rule: no line point,
    a hollow low-coverage marker instead, named in the caption."""
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=90).run()
    at.switch_page("views/history.py").run()
    at.selectbox(key="hist_focus").set_value("ES").run()
    assert not at.exception, [e.message for e in at.exception]
    traces = json.loads(at.get("plotly_chart")[0].proto.spec)["data"]
    low = [t for t in traces if t.get("name") == "ES · low coverage"]
    assert low and low[0]["x"] == ["2025-04-01T00:00:00.000000"]
    assert any("ES 2025-04 (95.0 % of hours)" in c.value for c in at.caption)
