"""M&V independent check of the PW04-CD-01 hand-off (Gate 2 monthly, Gate 4 liquidity).

    python -m metrics.mv_check_pw04_cd01
    python -m metrics.mv_check_pw04_cd01 --out data/processed/indicators/mv_check_pw04_cd01_2026-11.md

What it does, reading only the committed CSVs (no raw data, no code from metrics.gate2_monthly):

1. Re-derives every Gate 2 share, score and verdict from ``gate2_monthly_2026-11.csv`` with a
   separate implementation of the PW04-MV-01 rules, and compares it with Coding's
   ``gate2_monthly_vs_se3_2026-11.csv`` and ``gate2_monthly_verdicts_2026-11.csv``.
2. Re-derives the Gate 4 liquidity scores and verdicts from the window rows of
   ``futures_liquidity_2026-11-27.csv`` and compares them with ``..._verdicts_2026-11-27.csv``.
3. Sensitivities M&V needs to answer Coding's questions:
   - Q-C8: recent window fixed at the data-lock month vs the run to 2025-12;
   - Q-C9: what an absolute floor or a stricter bar would change in Gate 2;
   - Gate 4 Q1/Q4: verdicts under each SE3 reference and under the "common periods" view.

Rules: docs/methods/gate2-gate4-rules-pw04-draft.md. Values marked [choice] there are the
constants below.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IND = ROOT / "data" / "processed" / "indicators"

MONTHLY = IND / "gate2_monthly_2026-11.csv"
CODING_COMPARE = IND / "gate2_monthly_vs_se3_2026-11.csv"
CODING_VERDICTS = IND / "gate2_monthly_verdicts_2026-11.csv"
FUT = IND / "futures_liquidity_2026-11-27.csv"
FUT_VERDICTS = IND / "futures_liquidity_verdicts_2026-11-27.csv"

BENCH = "SE3"
CRISIS_YEAR = "2022"
RECENT_N, MIN_RECENT, MIN_HIST = 12, 9, 48
TOL = {"capture_rate": 2.0, "spread_4h": 0.0}          # % margin tolerance [choice]
COL = {"capture_rate": "capture_rate_wind_onshore", "spread_4h": "spread_4h_eur_mwh"}
PASS_SHARE, COND_SHARE = 0.60, 0.40                     # [choice]
TREND_FLAG = -2.0                                       # points a year [choice]
LIQ_PASS, LIQ_COND = 1.0, 0.5                           # ratio to SE3 [choice]
MATS = ("Month", "Quarter", "Year")
ATOL = 1e-9


# --------------------------------------------------------------------------- #
# Gate 2, written from the rules text
# --------------------------------------------------------------------------- #
def margin_table(monthly: pd.DataFrame, indicator: str) -> pd.DataFrame:
    """zone x month margin vs SE3, % ; NaN where either value is missing."""
    wide = monthly.pivot(index="month", columns="zone", values=COL[indicator])
    return (wide.div(wide[BENCH], axis=0) - 1.0) * 100.0


def months_in(all_months: list[str], window: str, crisis: str, last: str | None = None) -> list[str]:
    ms = sorted(m for m in all_months if last is None or m <= last)
    if crisis == "excluded":
        ms = [m for m in ms if not m.startswith(CRISIS_YEAR)]
    return ms[-RECENT_N:] if window == "recent" else ms


def score(share: float, n: int, window: str) -> str:
    if n < (MIN_RECENT if window == "recent" else MIN_HIST):
        return "ND"
    return "2" if share >= PASS_SHARE else "1" if share >= COND_SHARE else "0"


def compare(monthly: pd.DataFrame, last: str | None = None, tol: dict | None = None,
            measure: str = "at_least") -> pd.DataFrame:
    """One row per zone x indicator x window x crisis setting.

    measure="at_least": share of months with margin >= -tol (the rule).
    measure="better":   share of months with margin > 0 (Flower's stricter reading).
    """
    tol = tol or TOL
    all_months = sorted(monthly["month"].unique())
    rows = []
    for ind in COL:
        m = margin_table(monthly, ind)
        for crisis in ("included", "excluded"):
            for window in ("recent", "historical"):
                sel = months_in(all_months, window, crisis, last)
                sub = m.loc[m.index.isin(sel)]
                for zone in sub.columns:
                    v = sub[zone].dropna()
                    n = len(v)
                    at_least = float((v >= -tol[ind]).mean()) if n else np.nan
                    better = float((v > 0).mean()) if n else np.nan
                    used = at_least if measure == "at_least" else better
                    rows.append(dict(zone=zone, indicator=ind, window=window, crisis_2022=crisis,
                                     n_months=n, share_at_least_as_good=at_least,
                                     share_better=better, score=score(used, n, window)))
    return pd.DataFrame(rows)


def verdicts(comp: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (zone, crisis), g in comp.groupby(["zone", "crisis_2022"]):
        sc = {f"{r.indicator}_{r.window}": r.score for r in g.itertuples()}
        cr_ok = sc["capture_rate_recent"] == "2" and sc["capture_rate_historical"] == "2"
        sp_ok = "0" not in (sc["spread_4h_recent"], sc["spread_4h_historical"])
        out.append(dict(zone=zone, crisis_2022=crisis, **sc,
                        gate2_verdict="PASS" if cr_ok and sp_ok else "CONDITIONAL"))
    return pd.DataFrame(out)


def own_trend(monthly: pd.DataFrame, crisis: str) -> pd.Series:
    df = monthly.dropna(subset=[COL["capture_rate"]])
    if crisis == "excluded":
        df = df[~df["month"].str.startswith(CRISIS_YEAR)]
    res = {}
    for zone, g in df.groupby("zone"):
        p = pd.PeriodIndex(g["month"], freq="M")
        x = p.year + (p.month - 0.5) / 12
        res[zone] = np.polyfit(x.to_numpy(float), g[COL["capture_rate"]].to_numpy(float) * 100, 1)[0]
    return pd.Series(res)


# --------------------------------------------------------------------------- #
# Gate 4 liquidity, written from the rules text
# --------------------------------------------------------------------------- #
def liq_score(r: float) -> str:
    if pd.isna(r):
        return "ND"
    return "2" if r >= LIQ_PASS else "1" if r >= LIQ_COND else "0"


def liq_verdicts(fut: pd.DataFrame, view: str = "all_listed") -> pd.DataFrame:
    w = fut[(fut["period"] == "window") & (fut["view"] == view) & (fut["product"] == "Base")]
    rows = []
    for col, ref in (("ratio_to_se3_zonal", "SE3"), ("ratio_to_nordic_system", "NORDIC")):
        for area in ("SE3", "NL", "DE", "ES", "PL", "LT", "IT"):
            a = w[w["futures_area"] == area].set_index("maturity_type")[col]
            r = {m: (a.get(m, 0.0) if len(a) else np.nan) for m in MATS}
            s = {m: liq_score(r[m]) for m in MATS}
            if s["Year"] == "0" and s["Quarter"] == "0":
                v = "FAIL"
            elif all(x == "2" for x in s.values()):
                v = "PASS"
            else:
                v = "CONDITIONAL"
            rows.append(dict(futures_area=area, reference=ref,
                             **{f"ratio_{m.lower()}": r[m] for m in MATS},
                             **{f"score_{m.lower()}": s[m] for m in MATS},
                             gate4_liquidity_verdict=v))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# Checks against Coding's files
# --------------------------------------------------------------------------- #
def check_gate2(mine: pd.DataFrame, mv: pd.DataFrame) -> list[str]:
    theirs = pd.read_csv(CODING_COMPARE, dtype={"score": str})
    k = ["zone", "indicator", "window", "crisis_2022"]
    j = theirs.merge(mine, on=k, suffixes=("_c", "_m"))
    issues = []
    if len(j) != len(theirs):
        issues.append(f"rows: Coding {len(theirs)}, matched {len(j)}")
    for c in ("n_months", "share_at_least_as_good", "share_better"):
        bad = j[~np.isclose(j[f"{c}_c"], j[f"{c}_m"], atol=ATOL, equal_nan=True)]
        issues += [f"{c} differs: {r.zone} {r.indicator} {r.window} {r.crisis_2022}" for r in bad.itertuples()]
    bad = j[j["score_c"].astype(str) != j["score_m"].astype(str)]
    issues += [f"score differs: {r.zone} {r.indicator} {r.window} {r.crisis_2022}" for r in bad.itertuples()]
    tv = pd.read_csv(CODING_VERDICTS, dtype=str)
    jv = tv.merge(mv.astype(str), on=["zone", "crisis_2022"], suffixes=("_c", "_m"))
    issues += [f"verdict differs: {r.zone} {r.crisis_2022}" for r in jv.itertuples()
               if r.gate2_verdict_c != r.gate2_verdict_m]
    return issues


def check_gate4(mine: pd.DataFrame) -> list[str]:
    theirs = pd.read_csv(FUT_VERDICTS, dtype={f"score_{m.lower()}": str for m in MATS})
    j = theirs.merge(mine, on=["futures_area", "reference"], suffixes=("_c", "_m"))
    issues = [] if len(j) == len(theirs) else [f"rows: Coding {len(theirs)}, matched {len(j)}"]
    for m in MATS:
        c = f"ratio_{m.lower()}"
        bad = j[~np.isclose(j[f"{c}_c"], j[f"{c}_m"], atol=1e-3, equal_nan=True)]
        issues += [f"{c} differs: {r.futures_area} vs {r.reference}" for r in bad.itertuples()]
    issues += [f"verdict differs: {r.futures_area} vs {r.reference}" for r in j.itertuples()
               if r.gate4_liquidity_verdict_c != r.gate4_liquidity_verdict_m]
    return issues


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else
                                       (f"{v:.2f}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(lines)


def verdict_grid(vs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    out = None
    for name, v in vs.items():
        t = v.pivot(index="zone", columns="crisis_2022", values="gate2_verdict")
        t = (t["included"] + " / " + t["excluded"]).rename(name)
        out = t.to_frame() if out is None else out.join(t)
    return out.reset_index()


def build_report() -> str:
    monthly = pd.read_csv(MONTHLY, dtype={"month": str})
    comp = compare(monthly)
    ver = verdicts(comp)
    g2_issues = check_gate2(comp, ver)

    fut = pd.read_csv(FUT)
    liq = liq_verdicts(fut)
    g4_issues = check_gate4(liq)

    # Q-C8: the window as it was (to 2025-12) and as it is at the lock (to 2026-11)
    v_2512 = verdicts(compare(monthly, last="2025-12"))

    # Q-C9: candidate floors / stricter bars
    better = verdicts(compare(monthly, measure="better"))
    tol0 = verdicts(compare(monthly, tol={"capture_rate": 0.0, "spread_4h": 0.0}))
    recent = monthly[monthly["month"].isin(months_in(sorted(monthly["month"].unique()), "recent", "included"))]
    cr_recent = recent.groupby("zone")[COL["capture_rate"]].mean()
    trend = own_trend(monthly, "included")
    floor_rows = []
    for z in sorted(monthly["zone"].unique()):
        floor_rows.append(dict(zone=z, cr_recent_mean=cr_recent.get(z, np.nan),
                               own_trend_pts_yr=trend.get(z, np.nan),
                               below_0_85=bool(cr_recent.get(z, 1) < 0.85),
                               below_0_80=bool(cr_recent.get(z, 1) < 0.80),
                               trend_flag=bool(trend.get(z, 0) < TREND_FLAG)))
    floors = pd.DataFrame(floor_rows)

    grid = verdict_grid({"rule as drafted (to 2026-11)": ver,
                         "recent fixed at 2025-12": v_2512,
                         "share strictly better ≥ 60%": better,
                         "tolerance 0 instead of 2%": tol0})

    liq_common = liq_verdicts(fut, view="common_periods")
    lg = liq.pivot(index="futures_area", columns="reference", values="gate4_liquidity_verdict")
    lc = liq_common.pivot(index="futures_area", columns="reference", values="gate4_liquidity_verdict")
    liq_grid = pd.DataFrame({"vs SE3 zonal (all listed)": lg["SE3"], "vs Nordic system (all listed)": lg["NORDIC"],
                             "vs SE3 zonal (common periods)": lc["SE3"],
                             "vs Nordic system (common periods)": lc["NORDIC"]}).reset_index()

    ok = lambda xs: "**match** (0 differences)" if not xs else f"**{len(xs)} differences**: " + "; ".join(xs[:20])
    return "\n".join([
        "# M&V check of the PW04-CD-01 hand-off",
        "",
        "Generated by `python -m metrics.mv_check_pw04_cd01` from the committed CSVs on `main` (931e0b7). "
        "Independent implementation of the PW04-MV-01 draft rules; no code from `metrics.gate2_monthly` or "
        "`metrics.futures_liquidity` is imported.",
        "",
        "## 1. Reproduction",
        "",
        f"- Gate 2 comparison table ({len(comp)} rows: shares, months, scores) and verdicts: {ok(g2_issues)}",
        f"- Gate 4 liquidity ratios, scores and verdicts ({len(liq)} rows): {ok(g4_issues)}",
        "",
        "## 2. Gate 2 verdicts under the rule and under the options for Q-C8 / Q-C9 (2022 in / out)",
        "",
        md(grid),
        "",
        "## 3. Absolute-floor candidates for Q-C9 (capture rate, recent window, 2022 included)",
        "",
        md(floors),
        "",
        "## 4. Gate 4 liquidity verdict by SE3 reference and view (Q1, Q4, Q6 of the futures report)",
        "",
        md(liq_grid),
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    rep = build_report()
    if a.out:
        a.out.write_text(rep, encoding="utf-8")
    print(rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
