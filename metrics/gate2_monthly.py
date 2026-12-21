"""Gate 2 month by month against SE3 (PW04-MV-01 rules, reference implementation).

    python -m metrics.gate2_monthly                 # 13 screen zones, all complete months
    python -m metrics.gate2_monthly --zones SE3 ES

Step 1 builds one row per zone x calendar month (CET/CEST) from the screen dataset
(``data/processed/entsoe/hourly`` and ``native_prices``), reusing ``metrics.gate2`` for the
capture and spread formulas. Step 2 compares every zone with SE3 on the same month and
scores it twice (recent, historical), with and without 2022. Beside them, one row per
zone x calendar year over all the year's hours (reported only), the last year a part year.
Rules: ``docs/methods/gate2-gate4-rules-pw04-draft.md``.

Writes, in ``data/processed/indicators/``:
  gate2_monthly_<last month>.csv          zone x month indicators
  gate2_yearly_<last month>.csv           zone x year indicators, over all the year's hours
  gate2_monthly_vs_se3_<last month>.csv   zone x window x crisis switch: shares, margins, scores
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from harmonise.clock import MARKET_TZ
from metrics import thresholds
from metrics.gate2 import (
    SCREEN_DIR,
    SCREEN_ZONES,
    capture,
    daily_spreads,
    min_valid_hours,
)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "processed" / "indicators"

# Rule values: config/thresholds_pw04.csv (meaning, status and source of each are there)
_T = thresholds.read("gate2", [
    "benchmark", "crisis_year", "valid_hour_share", "low_baseload", "min_spread_day_share",
    "recent_months", "min_recent_months", "min_historical_months", "min_trend_months",
    "tolerance_capture_rate", "tolerance_spread", "pass_share", "conditional_share",
    "trend_flag", "mandatory_indicators"])
BENCHMARK = _T["benchmark"]
CRISIS_YEAR = _T["crisis_year"]
VALID_HOUR_PCT = _T["valid_hour_share"]
LOW_BASELOAD_EUR_MWH = _T["low_baseload"]
MIN_SPREAD_DAY_SHARE = _T["min_spread_day_share"]
RECENT_MONTHS = _T["recent_months"]
MIN_RECENT_MONTHS = _T["min_recent_months"]
MIN_HIST_MONTHS = _T["min_historical_months"]
MIN_TREND_MONTHS = _T["min_trend_months"]
TOL_CR_PTS = _T["tolerance_capture_rate"]
TOL_SPREAD = _T["tolerance_spread"]
PASS_SHARE = _T["pass_share"]
COND_SHARE = _T["conditional_share"]
TREND_FLAG_PTS_PER_YEAR = _T["trend_flag"]
MANDATORY = _T["mandatory_indicators"]

# Technical, not a rule: a margin of exactly -2 % computes as -2.0000000000000018, so the
# cut-offs are compared with this allowance to keep "exactly at the cut-off" on the right side.
FLOAT_GUARD = 1e-9

INDICATORS = {
    # name: (column, margin function, tolerance, mandatory)
    "capture_rate": ("capture_rate_wind_onshore", "points", TOL_CR_PTS, "capture_rate" in MANDATORY),
    "spread_4h": ("spread_4h_eur_mwh", "ratio", TOL_SPREAD, "spread_4h" in MANDATORY),
}
_unknown = set(MANDATORY) - set(INDICATORS)
if _unknown:
    raise ValueError(f"mandatory_indicators names unknown indicators: {sorted(_unknown)}")


# --------------------------------------------------------------------------- #
# Step 1: zone x month table
# --------------------------------------------------------------------------- #
def month_key(index: pd.DatetimeIndex) -> pd.PeriodIndex:
    """Calendar month of each UTC timestamp, in market time."""
    return index.tz_convert(MARKET_TZ).tz_localize(None).to_period("M")


# Wind indicators that the 98 % rule empties. Each gets a reported-only twin, ``<column>_low_coverage``:
# the same formula over the hours that have both price and wind, filled only when the period fails the
# rule (flag_low_coverage_wind), so charts can show it marked as low coverage. No score reads it.
WIND_COLUMNS = ["capture_rate_wind_onshore", "capture_rate_nonneg_wind_onshore", "energy_wind_onshore_gwh",
                "wind_share_neg_pct", "wind_share_nonpos_pct"]
LOW_COVERAGE_MIN_PCT = 90   # [choice] below this share of hours with price and wind, no value is shown at all


def low_coverage_values(values: dict, low_base: bool) -> dict:
    """``<column>_low_coverage`` twins of WIND_COLUMNS from values computed without the 98 % rule:
    filled only for a period that fails it and still has LOW_COVERAGE_MIN_PCT of its hours with
    price and wind. The capture
    rates stay empty when |baseload| < 5 EUR/MWh, as in the main columns."""
    show = values["flag_low_coverage_wind"] and values["coverage_wind_pct"] >= LOW_COVERAGE_MIN_PCT
    out = {}
    for c in WIND_COLUMNS:
        v = values[c]
        if c.startswith("capture_rate") and low_base:
            v = np.nan
        out[f"{c}_low_coverage"] = v if show else np.nan
    return out


def period_values(h: pd.DataFrame, n: pd.DataFrame, spread_4h: pd.Series, n_days: int) -> dict:
    """Gate 2 values over one period (a month or a year) of one zone.

    ``h``: the period's hourly rows (every local hour), ``n``: its native-step prices,
    ``spread_4h``: the 4-hour spread of its valid days, ``n_days``: its number of days.
    The price is **valid** when at least 98 % of the expected hours have a price; the capture
    rate also needs 98 % of hours with both price and wind, otherwise it is empty and
    ``flag_low_coverage_wind`` is set. Empty too if |mean price| < 5 EUR/MWh. The spread
    needs 90 % of the days valid. Values: config/thresholds_pw04.csv.
    """
    expected = len(h)
    p = h["price_eur_mwh"]
    need = min_valid_hours(expected, VALID_HOUR_PCT)
    price_ok = int(p.notna().sum()) >= need
    cap = capture(p, h["gen_wind_onshore_mw"])
    wind_ok = price_ok and cap["n_hours"] >= need
    low_base = wind_ok and abs(cap["baseload"]) < LOW_BASELOAD_EUR_MWH
    neg = n["price_eur_mwh"].dropna()
    dt_h = n.loc[neg.index, "mtu_minutes"] / 60
    base_any = cap["n_hours"] > 0 and abs(cap["baseload"]) < LOW_BASELOAD_EUR_MWH
    raw = {
        "capture_rate_wind_onshore": cap["capture_rate"],
        "capture_rate_nonneg_wind_onshore": cap["capture_rate_nonneg"],
        "energy_wind_onshore_gwh": cap["energy_mwh"] / 1000,
        "wind_share_neg_pct": _wind_share_nonpos(p, h["gen_wind_onshore_mw"], strict=True),
        "wind_share_nonpos_pct": _wind_share_nonpos(p, h["gen_wind_onshore_mw"]),
        "coverage_wind_pct": cap["n_hours"] / expected * 100,
        "flag_low_coverage_wind": not wind_ok,
    }
    return {
        "expected_hours": expected,
        "coverage_price_pct": p.notna().sum() / expected * 100,
        "price_mean_eur_mwh": float(p.mean()) if price_ok else np.nan,
        "capture_rate_wind_onshore": cap["capture_rate"] if wind_ok and not low_base else np.nan,
        "capture_rate_nonneg_wind_onshore": (cap["capture_rate_nonneg"]
                                             if wind_ok and not low_base else np.nan),
        "energy_wind_onshore_gwh": cap["energy_mwh"] / 1000 if wind_ok else np.nan,
        "neg_time_share_pct": (float(dt_h[neg < 0].sum() / dt_h.sum() * 100)
                               if price_ok and dt_h.sum() else np.nan),
        # Reported only (findings log 1.3 / 3.1): zero prices count too, for markets with a 0 floor (IT).
        "nonpos_time_share_pct": (float(dt_h[neg <= 0].sum() / dt_h.sum() * 100)
                                  if price_ok and dt_h.sum() else np.nan),
        "wind_share_neg_pct": _wind_share_nonpos(p, h["gen_wind_onshore_mw"], strict=True) if wind_ok else np.nan,
        "wind_share_nonpos_pct": _wind_share_nonpos(p, h["gen_wind_onshore_mw"]) if wind_ok else np.nan,
        "spread_4h_eur_mwh": (float(spread_4h.mean()) if len(spread_4h) >= MIN_SPREAD_DAY_SHARE * n_days
                              else np.nan),
        "n_spread_days": len(spread_4h),
        "flag_low_coverage_wind": not wind_ok,
        "flag_low_baseload": bool(low_base),
        "coverage_wind_pct": raw["coverage_wind_pct"],
        **low_coverage_values(raw, base_any),
    }


def _wind_share_nonpos(price: pd.Series, gen: pd.Series, strict: bool = False) -> float:
    """Share of onshore wind energy produced in hours with a price <= 0 (< 0 if ``strict``), %,
    over the hours with both values."""
    both = price.notna() & gen.notna()
    g = gen[both].clip(lower=0)
    total = float(g.sum())
    low = price[both] < 0 if strict else price[both] <= 0
    return float(g[low].sum() / total * 100) if total else np.nan


def _spreads_by_month(native: pd.DataFrame) -> pd.Series:
    spreads = daily_spreads(native["price_eur_mwh"], native["mtu_minutes"])["spread_4h"]
    spreads.index = pd.PeriodIndex(pd.to_datetime(spreads.index), freq="M")
    return spreads


def zone_months(hourly: pd.DataFrame, native: pd.DataFrame, zone: str) -> pd.DataFrame:
    """One row per calendar month for one zone (``complete_months`` keeps the complete ones).
    A month is **complete** when its last local day is in the data."""
    hm = month_key(hourly.index)
    nm = month_key(native.index)
    spreads = _spreads_by_month(native)
    rows = []
    for m, h in hourly.groupby(hm):
        rows.append({"zone": zone, "month": str(m), "year": m.year,
                     **period_values(h, native[nm == m], spreads[spreads.index == m], m.days_in_month)})
    return pd.DataFrame(rows)


def zone_years(hourly: pd.DataFrame, native: pd.DataFrame, zone: str, last_complete: str) -> pd.DataFrame:
    """One row per calendar year for one zone, over its hours up to the end of ``last_complete``.

    Values over all the year's hours (and valid days), not the mean of the monthly values, with
    the monthly rules applied to the year. A year cut short by ``last_complete`` is a part year.
    """
    end = pd.Period(last_complete, freq="M")
    hourly = hourly[month_key(hourly.index) <= end]
    native = native[month_key(native.index) <= end]
    hm, nm = month_key(hourly.index), month_key(native.index)
    spreads = _spreads_by_month(native)
    rows = []
    for y in sorted(set(hm.year)):
        months = hm[hm.year == y]
        first, last = months.min(), months.max()
        h = hourly[hm.year == y]
        n_days = len(set(h.index.tz_convert(MARKET_TZ).date))
        rows.append({"zone": zone, "year": y, "first_month": str(first), "last_month": str(last),
                     "part_year": not (first.month == 1 and last.month == 12),
                     **period_values(h, native[nm.year == y], spreads[spreads.index.year == y], n_days)})
    return pd.DataFrame(rows)


def load_zone(zone: str, screen_dir: Path = SCREEN_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    hourly = pd.read_parquet(screen_dir / "hourly" / f"{zone}.parquet")
    native = pd.read_parquet(screen_dir / "native_prices" / f"{zone}.parquet")
    # drop the partial first local day (data start at 2018-12-31 23:00 UTC = 2019-01-01 00:00 CET)
    keep = lambda df: df[df.index.tz_convert(MARKET_TZ).year >= 2019]
    return keep(hourly), keep(native)


def last_complete_month(hourly: pd.DataFrame) -> str:
    """Latest month whose last local day has a price (rules draft 1.1); the screen grid runs to year end."""
    last_day = hourly["price_eur_mwh"].dropna().index.max().tz_convert(MARKET_TZ)
    month = pd.Period(last_day, freq="M")
    return str(month if last_day.day == month.days_in_month else month - 1)


def complete_months(table: pd.DataFrame, last_complete: str) -> pd.DataFrame:
    return table[table["month"] <= last_complete]


# --------------------------------------------------------------------------- #
# Step 2: comparison with SE3, month by month
# --------------------------------------------------------------------------- #
def margins(monthly: pd.DataFrame, column: str, kind: str) -> pd.DataFrame:
    """Margin of every zone against SE3 on the same month.

    points: (x_z / x_SE3 - 1) x 100, i.e. % better or worse than SE3 that month.
    ratio:  same formula, used for the spread (EUR/MWh), so both read as % of SE3.
    A month without a value for the zone or for SE3 has no margin.
    """
    wide = monthly.pivot(index="month", columns="zone", values=column)
    bench = wide[BENCHMARK]
    m = (wide.div(bench, axis=0) - 1) * 100
    m[bench.abs() < 1e-9] = np.nan
    out = m.stack(future_stack=True).rename("margin_pct").reset_index()
    return out.dropna(subset=["margin_pct"])


def window_months(all_months: list[str], window: str, crisis_off: bool) -> list[str]:
    months = sorted(all_months)
    if crisis_off:
        months = [m for m in months if not m.startswith(str(CRISIS_YEAR))]
    if window == "recent":
        return months[-RECENT_MONTHS:]
    return months


def trend_pts_per_year(marg: pd.DataFrame) -> float:
    """OLS slope of the monthly margin on time, in points per year."""
    if len(marg) < MIN_TREND_MONTHS:
        return np.nan
    t = pd.PeriodIndex(marg["month"], freq="M")
    x = (t.year + (t.month - 0.5) / 12).to_numpy(dtype=float)
    y = marg["margin_pct"].to_numpy(dtype=float)
    return float(np.polyfit(x, y, 1)[0])


def summarise(marg: pd.DataFrame, tol: float, min_months: int) -> dict:
    """Share of months better, share at least as good, mean margins, score 2/1/0/ND."""
    n = len(marg)
    v = marg["margin_pct"]
    better, worse = v[v > 0], v[v < 0]
    at_least = (v >= -tol - FLOAT_GUARD).mean() if n else np.nan
    if n < min_months:
        score = "ND"
    elif at_least >= PASS_SHARE:
        score = "2"
    elif at_least >= COND_SHARE:
        score = "1"
    else:
        score = "0"
    return {
        "n_months": n,
        "share_better": float((v > 0).mean()) if n else np.nan,
        "share_at_least_as_good": float(at_least) if n else np.nan,
        "mean_margin_when_better_pct": float(better.mean()) if len(better) else np.nan,
        "mean_margin_when_worse_pct": float(worse.mean()) if len(worse) else np.nan,
        "mean_margin_pct": float(v.mean()) if n else np.nan,
        "score": score,
    }


def below_trend_flag(trend):
    """True where a zone's own trend is below the flag cut-off (exactly at it: no flag)."""
    return trend < TREND_FLAG_PTS_PER_YEAR - FLOAT_GUARD


def own_trend(monthly: pd.DataFrame, crisis_off: bool) -> pd.Series:
    """Each zone's own monthly capture-rate trend (x100, points per year), not vs SE3.

    The SE3 comparison cannot see a zone falling if SE3 falls faster, so the zone's own
    trend is reported beside it and flagged when below TREND_FLAG_PTS_PER_YEAR.
    """
    df = monthly.dropna(subset=["capture_rate_wind_onshore"])
    if crisis_off:
        df = df[df["year"] != CRISIS_YEAR]
    out = {}
    for zone, g in df.groupby("zone"):
        out[zone] = trend_pts_per_year(pd.DataFrame({
            "month": g["month"], "margin_pct": g["capture_rate_wind_onshore"] * 100}))
    return pd.Series(out, name="own_trend_pts_per_year")


def compare(monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    all_months = sorted(monthly["month"].unique())
    for name, (col, kind, tol, mandatory) in INDICATORS.items():
        marg = margins(monthly, col, kind)
        for crisis_off in (False, True):
            for window in ("recent", "historical"):
                months = window_months(all_months, window, crisis_off)
                min_n = MIN_RECENT_MONTHS if window == "recent" else MIN_HIST_MONTHS
                for zone, g in marg[marg["month"].isin(months)].groupby("zone"):
                    s = summarise(g, tol, min_n)
                    rows.append({
                        "zone": zone, "indicator": name, "mandatory": mandatory,
                        "window": window, "crisis_2022": "excluded" if crisis_off else "included",
                        "first_month": months[0], "last_month": months[-1], **s,
                        "trend_pts_per_year": trend_pts_per_year(g) if window == "historical" else np.nan,
                    })
    out = pd.DataFrame(rows)
    own = {c: own_trend(monthly, c == "excluded") for c in ("included", "excluded")}
    out["own_trend_pts_per_year"] = [
        own[r.crisis_2022].get(r.zone, np.nan)
        if (r.indicator == "capture_rate" and r.window == "historical") else np.nan
        for r in out.itertuples()]
    out["flag_falling_trend"] = below_trend_flag(out["own_trend_pts_per_year"])
    return out


def gate2_verdict(scores: dict[str, str]) -> str:
    """Gate 2 verdict for one zone, one crisis setting.

    Gate 2 has no deal breaker (Flower's three sit in Gates 3, 4 and 5), so it never fails
    on its own: FAIL is not used. CONDITIONAL if any mandatory score (recent or
    historical) is 1, 0 or ND, or the spread scores 0. PASS otherwise.
    """
    is_mandatory = lambda key: key.rsplit("_", 1)[0] in MANDATORY   # "capture_rate_recent"
    mand = [v for k, v in scores.items() if is_mandatory(k)]
    other = [v for k, v in scores.items() if not is_mandatory(k)]
    if any(v != "2" for v in mand) or "0" in other:
        return "CONDITIONAL"
    return "PASS"


LABELS = {"capture_rate": "capture rate", "spread_4h": "spread"}


def gate2_reason(g: pd.DataFrame) -> str:
    """The verdict in plain words, from one zone's ``compare`` rows for one crisis setting:
    every score that makes it CONDITIONAL, or what makes it PASS, then a falling-trend note."""
    rows = {(r.indicator, r.window): r for r in g.itertuples()}
    causes = []
    for (ind, win), r in rows.items():
        if r.score == "2" or (ind not in MANDATORY and r.score != "0"):
            continue
        name = f"{LABELS[ind]} {win}"
        if r.score == "ND":
            need = MIN_RECENT_MONTHS if win == "recent" else MIN_HIST_MONTHS
            causes.append(f"{name} ND: {r.n_months} valid months, needs {need}")
        else:
            cut, to = (PASS_SHARE, 2) if r.score == "1" else (COND_SHARE, 1)
            causes.append(f"{name} scores {r.score}: {thresholds.pct_text(r.share_at_least_as_good, cut)}"
                          f" of months at least as good as {BENCHMARK}, needs {thresholds.pct_text(cut)} for {to}")
    if not causes:
        for ind in INDICATORS:
            if ind in MANDATORY:
                shares = ", ".join(f"{w} {thresholds.pct_text(rows[(ind, w)].share_at_least_as_good)}"
                                   for w in ("recent", "historical") if (ind, w) in rows)
                causes.append(f"{LABELS[ind]} scores 2 in both windows ({shares} of months"
                              f" at least as good as {BENCHMARK})")
            else:
                causes.append(f"{LABELS[ind]} has no score 0")
    notes = [f"note: own {LABELS[r.indicator]} trend {r.own_trend_pts_per_year:+.1f} points a year,"
             " flagged, reported only" for r in rows.values() if r.flag_falling_trend]
    text = "; ".join(causes + notes)
    return text[:1].upper() + text[1:]


def verdicts(comp: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (zone, crisis), g in comp.groupby(["zone", "crisis_2022"]):
        sc = {f"{r.indicator}_{r.window}": r.score for r in g.itertuples()}
        rows.append({"zone": zone, "crisis_2022": crisis, **sc, "gate2_verdict": gate2_verdict(sc),
                     "reason": gate2_reason(g)})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zones", nargs="+", default=SCREEN_ZONES)
    ap.add_argument("--screen-dir", type=Path, default=SCREEN_DIR)
    args = ap.parse_args(argv)
    data = {z: load_zone(z, args.screen_dir) for z in args.zones}
    last = min(last_complete_month(h) for h, _ in data.values())   # latest month complete in every zone
    monthly = pd.concat([zone_months(h, n, z) for z, (h, n) in data.items()], ignore_index=True)
    monthly = complete_months(monthly, last)
    monthly.to_csv(OUT_DIR / f"gate2_monthly_{last}.csv", index=False)
    yearly = pd.concat([zone_years(h, n, z, last) for z, (h, n) in data.items()], ignore_index=True)
    yearly.to_csv(OUT_DIR / f"gate2_yearly_{last}.csv", index=False)
    comp = compare(monthly)
    comp.to_csv(OUT_DIR / f"gate2_monthly_vs_se3_{last}.csv", index=False)
    ver = verdicts(comp)
    ver.to_csv(OUT_DIR / f"gate2_monthly_verdicts_{last}.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(ver.to_string(index=False))


if __name__ == "__main__":
    main()
