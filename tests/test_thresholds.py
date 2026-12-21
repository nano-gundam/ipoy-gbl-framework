"""The PW04 threshold table and its loader."""
import shutil

import pytest

from metrics import gate2, thresholds

TABLE = thresholds.DEFAULT_PATH
GATE4 = ["se3_reference", "pass_ratio", "conditional_ratio", "scored_products", "euronext_lot_mw"]


def _copy(tmp_path, edit=None):
    path = tmp_path / "thresholds.csv"
    shutil.copy(TABLE, path)
    if edit:
        path.write_text(edit(path.read_text(encoding="utf-8")), encoding="utf-8")
    return path


def test_values_are_parsed_by_unit():
    t = thresholds.read("gate2", [r["setting"] for r in thresholds.rows() if r["gate"] == "gate2"])
    assert t["benchmark"] == "SE3"
    assert t["valid_hour_share"] == 98 and isinstance(t["valid_hour_share"], int)
    assert t["pass_share"] == 0.60 and t["trend_flag"] == -2.0
    assert t["mandatory_indicators"] == ("capture_rate",)
    g4 = thresholds.read("gate4", GATE4)
    assert g4["se3_reference"] == "EURONEXT_SE3"
    assert g4["scored_products"] == ("Month", "Quarter", "Year")
    assert g4["euronext_lot_mw"] == 1 and isinstance(g4["euronext_lot_mw"], int)


def test_missing_setting_stops_the_run():
    with pytest.raises(ValueError, match="missing"):
        thresholds.read("gate4", GATE4 + ["lot_size"])


def test_unknown_setting_stops_the_run():
    with pytest.raises(ValueError, match="unknown"):
        thresholds.read("gate4", ["pass_ratio", "conditional_ratio"])


def test_repeated_setting_stops_the_run(tmp_path):
    path = _copy(tmp_path, lambda s: s + "gate4,pass_ratio,2.0,ratio,working,x,y,z\n")
    with pytest.raises(ValueError, match="repeated"):
        thresholds.read("gate4", GATE4, path)


def test_unknown_status_stops_the_run(tmp_path):
    path = _copy(tmp_path, lambda s: s.replace(",working,", ",draft,", 1))
    with pytest.raises(ValueError, match="status"):
        thresholds.rows(path)


def test_pw03_and_pw04_valid_hour_share_agree():
    """PW03 keeps its own 98 % (its results are history). If Methodology changes the PW04
    value on purpose, change this test on purpose too."""
    pw04 = thresholds.read("gate2", [r["setting"] for r in thresholds.rows() if r["gate"] == "gate2"])
    assert pw04["valid_hour_share"] == gate2.VALID_SHARE_PCT
