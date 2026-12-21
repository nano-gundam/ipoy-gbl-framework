"""The app/ screen opens every page without an error, on the committed files."""
import json
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
PAGES = ["views/portfolio.py", "views/country.py", "views/history.py", "views/sources.py", "views/checklists.py",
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


def _text(at) -> str:
    return " ".join(m.value for m in at.markdown)


def test_gate4_verdict_is_read_against_the_reference_in_the_table():
    """Settled 11 Dec 2026: the Euronext SE3 EPAD. PL and LT have almost no Year and Quarter volume beside it."""
    import subprocess
    import sys
    code = ("from core import data; print(data.GATE4_REFERENCE, "
            "*(data.gate4_liquidity(z)['verdict'] for z in ('SE3', 'NL', 'DE-LU', 'ES', 'IT-SUD', 'PL', 'LT')))")
    out = subprocess.run([sys.executable, "-c", code], cwd=APP_DIR, capture_output=True, text=True, check=True)
    assert out.stdout.split() == ["EURONEXT_SE3", *["PASS"] * 5, "FAIL", "FAIL"]


def test_liquidity_page_names_the_gate4_reference():
    at = AppTest.from_file(str(APP_DIR / "streamlit_app.py"), default_timeout=90).run()
    at.switch_page("views/liquidity.py").run()
    text = _text(at)
    assert text.count("· Gate 4 verdict") == 1 and "Against Euronext SE3 EPAD · Gate 4 verdict" in text
    assert text.count("· comparison only") == 3
    assert "still open" not in text


def _cards() -> dict:
    import subprocess
    import sys
    code = ("import json; from core.scorecards import load_scorecards; print(json.dumps({k: {'verdicts': c.gate_verdicts, "
            "'scores': {i: x.score for i, x in c.checks.items()}, 'no_text': [i for i, x in c.checks.items() "
            "if not (x.evidence and x.evidence_long and x.urls)], 'section': len(c.section_md), "
            "'early': {g: [x.check_id for x in c.pass_without_verification(g)] for g in '135'}} "
            "for k, c in load_scorecards().items()}))")
    out = subprocess.run([sys.executable, "-c", code], cwd=APP_DIR, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_checklists_are_the_v1_9_results():
    cards = _cards()
    assert list(cards) == ["SE3", "NL", "DE-LU", "ES", "IT", "PL", "LT"]
    for country, c in cards.items():
        assert len(c["scores"]) == 15 and "G3-03" not in c["scores"], country
        assert not c["no_text"] and c["section"] > 1000, country
    verdicts = {k: "".join(c["verdicts"][g][0] for g in ("1", "3", "5", "overall")) for k, c in cards.items()}
    assert verdicts == {"SE3": "PPPP", "NL": "PPPP", "DE-LU": "PPPP", "ES": "CPPC", "IT": "PPPP",
                        "PL": "CPCC", "LT": "CCPC"}
    # changed by Methodology's rulings of 1 Dec: the v1.5 text still argues the older score
    assert cards["SE3"]["scores"]["G5-01"] == "2" and cards["IT"]["scores"]["G5-04"] == "1"


def test_pass_with_an_unverified_mandatory_check_is_flagged():
    early = {(k, g): ids for k, c in _cards().items() for g, ids in c["early"].items() if ids}
    assert early == {("PL", "3"): ["G3-02"]}
