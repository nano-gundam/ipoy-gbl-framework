"""Gate 2 indicators per local day and ISO week, with the monthly rules (for the app only).

    python -m metrics.gate2_periods                  # 13 screen zones, daily and weekly
    python -m metrics.gate2_periods --freq W

The day and week tables are not scored and feed no verdict. They show the same indicators
as ``metrics.gate2_monthly`` at a finer resolution, so the app can zoom into a month.
The rule values (98 % hours, |baseload| >= 5 EUR/MWh, 90 % of days with a spread) come from
``metrics.gate2_monthly``, which reads them from ``config/thresholds_pw04.csv``.
``metrics.gate2_monthly`` itself is not changed.

Writes, in ``data/processed/indicators/``:
  gate2_daily_<last month>.csv     zone x local day
  gate2_weekly_<last month>.csv    zone x ISO week (Monday to Sunday)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from harmonise.clock import MARKET_TZ
from metrics.gate2 import SCREEN_DIR, SCREEN_ZONES, daily_spreads, min_valid_hours
from metrics.gate2_monthly import (
    LOW_BASELOAD_EUR_MWH,
    MIN_SPREAD_DAY_SHARE,
    OUT_DIR,
    VALID_HOUR_PCT,
    last_complete_month,
    load_zone,
    low_coverage_values,
)

FREQS = {"D": "daily", "W": "weekly", "M": "monthly"}    # resolution -> output file stem


def period_key(index: pd.DatetimeIndex, freq: str) -> pd.PeriodIndex:
    """Local day, ISO week (Monday to Sunday) or calendar month of each UTC timestamp."""
    return index.tz_convert(MARKET_TZ).tz_localize(None).to_period(freq)


def zone_periods(hourly: pd.DataFrame, native: pd.DataFrame, zone: str, freq: str) -> pd.DataFrame:
    """One row per local day, week or month for one zone, with the monthly rules.

    Price valid with at least 98 % of its expected hours; capture rate also needs 98 % of hours
    with price and wind and |baseload| >= 5 EUR/MWh; spread needs a valid 4-hour spread on 90 %
    of its days. A period cut by the start or end of the data grid is dropped. Vectorised form of
    ``metrics.gate2.capture`` (same formulas, summed per period); with freq "M" it gives the
    same values as ``metrics.gate2_monthly.zone_months`` (tests/test_gate2_periods.py).
    """
    key = period_key(hourly.index, freq)
    p, g = hourly["price_eur_mwh"], hourly["gen_wind_onshore_mw"]
    both = p.notna() & g.notna()
    gc = g.clip(lower=0).where(both)
    pb = p.where(both)
    nonneg = both & (p >= 0)
    frame = pd.DataFrame({
        "expected": 1, "n_price": p.notna().astype(int), "price_sum": p.fillna(0),
        "n_both": both.astype(int), "pb_sum": pb.fillna(0), "g_sum": gc.fillna(0),
        "gp_sum": (gc * pb).fillna(0),
        "g_nn": gc.where(nonneg).fillna(0), "gp_nn": (gc * pb).where(nonneg).fillna(0),
        "g_np": gc.where(both & (p <= 0)).fillna(0),
        "g_neg": gc.where(both & (p < 0)).fillna(0),
    }, index=hourly.index)
    agg = frame.groupby(key).sum()

    nkey = period_key(native.index, freq)
    np_ = native["price_eur_mwh"]
    dt_h = (native["mtu_minutes"] / 60).where(np_.notna())
    neg_h = dt_h.where(np_ < 0)
    nonpos_h = dt_h.where(np_ <= 0)
    neg = pd.DataFrame({"t": dt_h.groupby(nkey).sum(), "neg": neg_h.groupby(nkey).sum(),
                        "nonpos": nonpos_h.groupby(nkey).sum()})

    sp = daily_spreads(native["price_eur_mwh"], native["mtu_minutes"])["spread_4h"]
    if len(sp):
        sp.index = pd.PeriodIndex(pd.to_datetime(sp.index), freq=freq)
        sp_mean, sp_n = sp.groupby(level=0).mean(), sp.groupby(level=0).size()
    else:
        sp_mean = sp_n = pd.Series(dtype=float)

    local = hourly.index.tz_convert(MARKET_TZ).tz_localize(None)
    first_day, last_day = local.min().normalize(), local.max().normalize()
    rows = []
    for m, a in agg.iterrows():
        if m.start_time < first_day or m.end_time.normalize() > last_day:   # cut by the data's start or end
            continue
        expected = int(a["expected"])
        need = min_valid_hours(expected, VALID_HOUR_PCT)
        price_ok = a["n_price"] >= need
        wind_ok = price_ok and a["n_both"] >= need
        baseload = a["pb_sum"] / a["n_both"] if a["n_both"] else np.nan
        low_base = wind_ok and abs(baseload) < LOW_BASELOAD_EUR_MWH
        cr_ok = wind_ok and not low_base and baseload != 0
        cap = a["gp_sum"] / a["g_sum"] if a["g_sum"] else np.nan
        cap_nn = a["gp_nn"] / a["g_nn"] if a["g_nn"] else np.nan
        t = neg["t"].get(m, 0.0)
        n_days = (m.end_time.normalize() - m.start_time.normalize()).days + 1
        n_sp = int(sp_n.get(m, 0))
        rows.append({
            "zone": zone, "period": str(m), "date": m.start_time.date().isoformat(),
            "year": m.start_time.year,
            "expected_hours": expected,
            "coverage_price_pct": a["n_price"] / expected * 100,
            "price_mean_eur_mwh": a["price_sum"] / a["n_price"] if price_ok else np.nan,
            "capture_rate_wind_onshore": cap / baseload if cr_ok else np.nan,
            "capture_rate_nonneg_wind_onshore": cap_nn / baseload if cr_ok else np.nan,
            "energy_wind_onshore_gwh": a["g_sum"] / 1000 if wind_ok else np.nan,
            "neg_time_share_pct": (float(neg["neg"].get(m, 0.0) / t * 100) if price_ok and t else np.nan),
            "nonpos_time_share_pct": (float(neg["nonpos"].get(m, 0.0) / t * 100) if price_ok and t
                                      else np.nan),
            "wind_share_neg_pct": (a["g_neg"] / a["g_sum"] * 100 if wind_ok and a["g_sum"] else np.nan),
            "wind_share_nonpos_pct": (a["g_np"] / a["g_sum"] * 100 if wind_ok and a["g_sum"] else np.nan),
            "spread_4h_eur_mwh": (float(sp_mean[m]) if n_sp and n_sp >= MIN_SPREAD_DAY_SHARE * n_days
                                  else np.nan),
            "n_spread_days": n_sp,
            "flag_low_coverage_wind": not wind_ok,
            "flag_low_baseload": bool(low_base),
            "coverage_wind_pct": a["n_both"] / expected * 100,
            **low_coverage_values({
                "capture_rate_wind_onshore": cap / baseload if baseload else np.nan,
                "capture_rate_nonneg_wind_onshore": cap_nn / baseload if baseload else np.nan,
                "energy_wind_onshore_gwh": a["g_sum"] / 1000,
                "wind_share_neg_pct": a["g_neg"] / a["g_sum"] * 100 if a["g_sum"] else np.nan,
                "wind_share_nonpos_pct": a["g_np"] / a["g_sum"] * 100 if a["g_sum"] else np.nan,
                "coverage_wind_pct": a["n_both"] / expected * 100,
                "flag_low_coverage_wind": not wind_ok,
            }, bool(a["n_both"]) and abs(baseload) < LOW_BASELOAD_EUR_MWH),
        })
    return pd.DataFrame(rows)


def last_complete_period(hourly: pd.DataFrame, freq: str) -> str:
    """Latest day, week or month whose last local day has a price."""
    last_day = hourly["price_eur_mwh"].dropna().index.max().tz_convert(MARKET_TZ).tz_localize(None)
    period = pd.Period(last_day, freq=freq)
    return str(period if last_day.normalize() >= period.end_time.normalize() else period - 1)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zones", nargs="+", default=SCREEN_ZONES)
    ap.add_argument("--screen-dir", type=Path, default=SCREEN_DIR)
    ap.add_argument("--freq", nargs="+", choices=["D", "W"], default=["D", "W"])
    args = ap.parse_args(argv)
    data = {z: load_zone(z, args.screen_dir) for z in args.zones}
    stem = min(last_complete_month(h) for h, _ in data.values())   # same file date as the monthly table
    for f in args.freq:
        t = pd.concat([zone_periods(h, n, z, f) for z, (h, n) in data.items()], ignore_index=True)
        last = min(last_complete_period(h, f) for h, _ in data.values())
        t = t[t["period"] <= last]
        out = OUT_DIR / f"gate2_{FREQS[f]}_{stem}.csv"
        t.to_csv(out, index=False)
        print(f"wrote {out} ({len(t)} rows, last {last})")


if __name__ == "__main__":
    main()
