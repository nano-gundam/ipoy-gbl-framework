"""M&V's independent re-derivation must match Coding's PW04-CD-01 tables exactly."""
import pandas as pd

from metrics import mv_check_pw04_cd01 as mv


def test_gate2_matches_coding():
    monthly = pd.read_csv(mv.MONTHLY, dtype={"month": str})
    comp = mv.compare(monthly)
    assert mv.check_gate2(comp, mv.verdicts(comp)) == []


def test_gate4_matches_coding():
    assert mv.check_gate4(mv.liq_verdicts(pd.read_csv(mv.FUT))) == []


def test_se3_fails_strict_bar_by_construction():
    # SE3 vs itself has margin 0 every month: share_better = 0, so the strict reading cannot be the rule.
    monthly = pd.read_csv(mv.MONTHLY, dtype={"month": str})
    v = mv.verdicts(mv.compare(monthly, measure="better"))
    assert set(v.loc[v.zone == "SE3", "gate2_verdict"]) == {"CONDITIONAL"}
