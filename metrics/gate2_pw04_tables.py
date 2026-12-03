"""Gate 2 and Gate 4 tables under the PW04-MV-01 rules, as one Markdown hand-off for MV.

    python -m metrics.gate2_pw04_tables \
        --monthly data/processed/indicators/gate2_monthly_2026-11.csv \
        --vs-se3 data/processed/indicators/gate2_monthly_vs_se3_2026-11.csv \
        --verdicts data/processed/indicators/gate2_monthly_verdicts_2026-11.csv \
        --previous data/processed/indicators/gate2_monthly_verdicts_2025-12.csv \
        --screen data/processed/indicators/gate2_screen_2026-11-15.csv \
        --liquidity data/processed/indicators/futures_liquidity_verdicts_2026-11-27.csv \
        --out data/processed/indicators/gate2_pw04_tables_2026-11.md

Reads the outputs of ``metrics.gate2_monthly`` (rules: docs/methods/gate2-gate4-rules-pw04-draft.md),
the yearly screen (for the Gate 4 back-test EV) and Coding's futures liquidity verdicts.
Computes nothing new except the back-test EV with the crisis switch and the summary layout.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from metrics.gate2_verdict import backtest_returns

ZONES = ["SE3", "NL", "DE-LU", "ES", "PL", "LT", "IT-SUD",
         "IT-NORD", "IT-CNOR", "IT-CSUD", "IT-CALA", "IT-SICI", "IT-SARD"]
COUNTRY = {"SE3": "SE3", "NL": "NL", "DE-LU": "DE-LU", "ES": "ES", "PL": "PL", "LT": "LT",
           "IT-SUD": "IT (IT-SUD)"}
CRISIS_YEAR = 2022


def pct(x, d=0, sign=False):
    if pd.isna(x):
        return "ND"
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def num(x, d=1, sign=False):
    if pd.isna(x):
        return "ND"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def get(comp, zone, ind, window, crisis):
    r = comp[(comp.zone == zone) & (comp.indicator == ind) & (comp.window == window)
             & (comp.crisis_2022 == crisis)]
    return r.iloc[0] if len(r) else None


def backtest_ev(screen: pd.DataFrame) -> pd.DataFrame:
    """Back-test EV (mean contract-year return, s = 40 %), with and without 2022.

    Excluded removes contract year 2022 (delivered in 2022) and 2023 (struck on 2022 prices),
    rules draft s.2.
    """
    rows = []
    for z in ZONES:
        r = backtest_returns(screen[screen.zone == z].set_index("year").sort_index()).dropna()
        out = r[~r.index.isin([CRISIS_YEAR, CRISIS_YEAR + 1])]
        rows.append({"zone": z, "ev_in": r.mean(), "n_in": len(r),
                     "ev_out": out.mean(), "n_out": len(out),
                     "worst_in": r.min(), "worst_out": out.min()})
    return pd.DataFrame(rows)


def build(a) -> str:
    monthly = pd.read_csv(a.monthly)
    comp = pd.read_csv(a.vs_se3, keep_default_na=False, na_values=[""])
    comp["score"] = comp["score"].astype(str)
    ver = pd.read_csv(a.verdicts, dtype=str)
    prev = pd.read_csv(a.previous, dtype=str)
    screen = pd.read_csv(a.screen)
    liq = pd.read_csv(a.liquidity, dtype=str)
    last = monthly["month"].max()
    rec = get(comp, "NL", "capture_rate", "recent", "included")
    rec_first, rec_last = rec.first_month, rec.last_month

    L = []
    L.append("# Gate 2 and Gate 4 tables under the PW04 rules (monthly, vs SE3, crisis switch)\n")
    L.append("From: Coding & Data · To: Methodology & Validation · Date: 03 Dec 2026  ")
    L.append("Rules: `docs/methods/gate2-gate4-rules-pw04-draft.md` (PW04-MV-01 draft), applied unchanged, "
             "including every **[choice]** value  ")
    L.append(f"Data: 13 zones, every complete month 2019-01 to {last} (2026 raw data from branch "
             "`data/2026-entsoe-raw`, raw file download 1 Dec 2026)  ")
    L.append("Code: `metrics/gate2_monthly.py` (MV's reference implementation, not modified) and "
             "`metrics/gate2_pw04_tables.py` (this layout)\n")
    L.append("> This file replaces the v1 tables of 15 Nov (yearly averages, non-negative-hours capture rate, "
             "G2-02 in Gate 2, knock-out). Those rules are superseded by the PW04 draft. The v1 numbers stay in "
             "`gate2_verdicts_2026-11-15.csv` and `gate2_country_verdicts_2026-11-15.csv`.\n")

    L.append("**Checks.**\n")
    L.append("- The screen dataset was rebuilt with 2026 added (`harmonise.build_screen`, years 2019-2026). "
             "Its 2019-2025 part is identical to the locked `data/processed/entsoe/` files, all 13 zones, "
             "hourly and native prices.")
    L.append("- The monthly table matches MV's `gate2_monthly_2025-12.csv` on 2019-2025 to 1e-6 in every column.")
    L.append("- The locked 2019-2025 data are unchanged. The three download gaps (IT-CSUD Oct 2025, "
             "IT-SARD Jul 2024, PL 2019 wind) were **not** re-downloaded: that waits for MV's go-ahead.\n")

    L.append("**Windows.** Recent = latest 12 complete months "
             f"(**{rec_first} to {rec_last}**, at least 9 valid). Historical = every complete month since "
             "2019-01 (at least 48 valid). Benchmark SE3. Crisis switch: every result is shown with 2022 "
             "included and excluded.\n")

    # ---------------- 1. Summary
    L.append("## 1. Summary: Gate 2 verdict per country\n")
    L.append("Score = share of months **at least as good as SE3** (capture rate: margin ≥ −2%; spread: ≥ SE3). "
             "2 if ≥ 60%, 1 if 40–60%, 0 below 40%, ND if too few valid months. "
             "PASS = capture rate scores 2 on both windows and the spread scores no 0; otherwise CONDITIONAL. "
             "Gate 2 has no FAIL.\n")
    rows = []
    for z, name in COUNTRY.items():
        cr_r = get(comp, z, "capture_rate", "recent", "included")
        cr_h = get(comp, z, "capture_rate", "historical", "included")
        sp_r = get(comp, z, "spread_4h", "recent", "included")
        sp_h = get(comp, z, "spread_4h", "historical", "included")
        cr_hx = get(comp, z, "capture_rate", "historical", "excluded")
        v_in = ver[(ver.zone == z) & (ver.crisis_2022 == "included")].gate2_verdict.iloc[0]
        v_out = ver[(ver.zone == z) & (ver.crisis_2022 == "excluded")].gate2_verdict.iloc[0]
        trend = cr_h.own_trend_pts_per_year
        tr = f"**{trend:+.1f} (flag)**" if cr_h.flag_falling_trend in (True, "True") else f"{trend:+.1f}"
        if z == "SE3":
            rows.append([name, "benchmark", "benchmark", "benchmark", tr,
                         f"{sp_r.score} / {sp_h.score}", f"**{v_in}** / **{v_out}**"])
            continue
        rows.append([
            name,
            f"{pct(cr_r.share_at_least_as_good)} ({cr_r.score}) · better {pct(cr_r.share_better)}, "
            f"{pct(cr_r.mean_margin_pct / 100, 1, True)}",
            f"{pct(cr_h.share_at_least_as_good)} ({cr_h.score}) · better {pct(cr_h.share_better)}",
            f"{pct(cr_hx.share_at_least_as_good)} ({cr_hx.score})",
            tr,
            f"{sp_r.score} / {sp_h.score}",
            f"**{v_in}** / **{v_out}**",
        ])
    L.append(md_table(["Country (zone)", "CR recent: at least as good (score) · better, mean margin",
                       "CR historical, 2022 in", "CR historical, 2022 out", "Own CR trend (pts/yr)",
                       "Spread score recent / historical", "Gate 2 (2022 in / out)"], rows))
    L.append("\nItaly is scored on IT-SUD, the zone with the most onshore wind energy (rules §1.6). "
             "Own CR trend = slope of the zone's own monthly capture rate (× 100), whole record, 2022 included; "
             "flag below −2 points a year. It is reported, not scored.\n")

    rows = []
    for z in ZONES[7:]:
        v_in = ver[(ver.zone == z) & (ver.crisis_2022 == "included")].iloc[0]
        rows.append([z, v_in.capture_rate_recent, v_in.capture_rate_historical, v_in.spread_4h_recent,
                     v_in.spread_4h_historical, f"**{v_in.gate2_verdict}**"])
    L.append("Other Italian zones (2022 included; the excluded verdicts are the same):\n")
    L.append(md_table(["Zone", "CR recent", "CR historical", "Spread recent", "Spread historical", "Gate 2"],
                      rows))

    # changes vs MV's 2025-12 run
    L.append("\n### What adding 2026 changed against MV's run to 2025-12\n")
    m = ver.merge(prev, on=["zone", "crisis_2022"], suffixes=("", "_prev"))
    rows = []
    for col in ["capture_rate_recent", "capture_rate_historical", "spread_4h_recent",
                "spread_4h_historical", "gate2_verdict"]:
        d = m[m[col] != m[col + "_prev"]]
        for (zone, v_old, v_new), g in d.groupby(["zone", col + "_prev", col]):
            rows.append([zone, col, " and ".join(sorted(g.crisis_2022)), v_old, v_new])
    prev_comp = pd.read_csv(Path(a.previous).with_name(Path(a.previous).name.replace("verdicts", "vs_se3")))
    for z in ZONES:
        t_old = get(prev_comp, z, "capture_rate", "historical", "included").own_trend_pts_per_year
        t_new = get(comp, z, "capture_rate", "historical", "included").own_trend_pts_per_year
        if (t_old < -2) != (t_new < -2) or abs(t_new - t_old) >= 0.5:
            rows.append([z, "own CR trend (pts/yr)", "included", f"{t_old:+.1f}" + (" flag" if t_old < -2 else ""),
                         f"{t_new:+.1f}" + (" flag" if t_new < -2 else "")])
    L.append(md_table(["Zone", "Field", "2022 setting", "To 2025-12", f"To {last}"], rows))
    L.append("\nNo capture-rate score changed. All 13 zones now PASS on both settings. The Italian zones' "
             "spreads were below SE3's in most months of 2025, but above it from March 2026 (8 to 10 of the 12 recent "
             "months), so their recent spread score rises to 2. "
             "LT's falling-trend flag drops off because its 2026 capture rate recovered.\n")

    # ---------------- 2. Capture rate monthly, recent window
    L.append(f"## 2. Capture rate, onshore wind, all hours: monthly, recent window ({rec_first} to {rec_last})\n")
    L.append("CR_m = (Σ G_h·P_h / Σ G_h) / mean(P_h) over the month's hours with both values. "
             "Empty (ND) if the month misses the 98% rule or |mean P| < 5 EUR/MWh. "
             "Margin vs SE3 = (CR_zone / CR_SE3 − 1) × 100.\n")
    months = [str(p) for p in pd.period_range(rec_first, rec_last, freq="M")]
    wide = monthly.pivot(index="zone", columns="month", values="capture_rate_wind_onshore")
    rows = [[z] + [num(wide.loc[z, mo], 2) for mo in months] for z in ZONES]
    L.append(md_table(["Zone"] + [mo[2:] for mo in months], rows))
    L.append("\nMargin against SE3, same month (%):\n")
    rows = []
    for z in ZONES[1:]:
        rows.append([z] + [num((wide.loc[z, mo] / wide.loc["SE3", mo] - 1) * 100, 0, True)
                           for mo in months])
    L.append(md_table(["Zone"] + [mo[2:] for mo in months], rows))

    # ---------------- 3. Historical, by year
    L.append("\n## 3. Capture rate, historical window: mean of the valid months per year\n")
    L.append("A summary of the monthly values for reading. The score uses the months, not these means.\n")
    years = sorted(monthly.year.unique())
    yr = monthly.groupby(["zone", "year"]).capture_rate_wind_onshore.agg(["mean", "count"])
    rows = []
    for z in ZONES:
        cells = []
        for y in years:
            mean, cnt = yr.loc[(z, y)] if (z, y) in yr.index else (np.nan, 0)
            full = 11 if y == years[-1] else 12
            cells.append(num(mean, 3) + ("" if cnt == full else f" ({int(cnt)})"))
        cr_h = get(comp, z, "capture_rate", "historical", "included")
        cells.append(num(cr_h.own_trend_pts_per_year, 1, True))
        rows.append([z] + cells)
    L.append(md_table(["Zone"] + [str(y) for y in years] + ["Own trend (pts/yr)"], rows))
    L.append("\n(n) = number of valid months when not a full year. 2026 has 11 complete months (Jan–Nov).\n")

    # ---------------- 4. Spread
    L.append(f"## 4. Battery 4-hour spread: monthly, recent window (EUR/MWh)\n")
    L.append("Daily spread = mean of the 4 highest-priced hours minus mean of the 4 lowest, on the native step "
             "(16 highest minus 16 lowest quarter-hours since 1 Oct 2025). Monthly value = mean over the valid days, at least 90% of "
             "days. Margin vs SE3 uses the same formula as the capture rate; a month is at least as good when the "
             "zone's spread ≥ SE3's.\n")
    wsp = monthly.pivot(index="zone", columns="month", values="spread_4h_eur_mwh")
    rows = [[z] + [num(wsp.loc[z, mo], 0) for mo in months] for z in ZONES]
    L.append(md_table(["Zone"] + [mo[2:] for mo in months], rows))

    # ---------------- 5. Full comparison
    L.append("\n## 5. Full comparison table: zone × indicator × window × crisis setting\n")
    L.append("at least = share of months at least as good as SE3 (the scored measure); better = share of months "
             "with margin > 0 (Flower's measure); margins are the mean % margin in the better and worse months; "
             "trend = OLS slope of the monthly margin vs SE3 (historical only).\n")
    rows = []
    for z in ZONES[1:]:
        for ind in ["capture_rate", "spread_4h"]:
            for w in ["recent", "historical"]:
                for c in ["included", "excluded"]:
                    r = get(comp, z, ind, w, c)
                    if r is None:
                        continue
                    rows.append([z, ind, w, c, int(r.n_months), pct(r.share_at_least_as_good),
                                 pct(r.share_better), num(r.mean_margin_when_better_pct, 1, True),
                                 num(r.mean_margin_when_worse_pct, 1, True),
                                 num(r.trend_pts_per_year, 1, True) if w == "historical" else "",
                                 r.score])
    L.append(md_table(["Zone", "Indicator", "Window", "2022", "Months", "At least", "Better",
                       "Margin better", "Margin worse", "Trend vs SE3 (%/yr)", "Score"], rows))

    # ---------------- 6. Gate 4
    L.append("\n## 6. Gate 4\n")
    L.append("### 6.1 Futures liquidity (deal breaker), from Coding's table of 27 Nov\n")
    L.append("Not recomputed here: `futures_liquidity_verdicts_2026-11-27.csv` (EEX Base, trade dates "
             "2026-08-06 to 2026-11-27). R = market volume / SE3 volume per product; score 2 if R ≥ 1, 1 if ≥ 0.5, "
             "0 below. FAIL if Year and Quarter both score 0; PASS if all three score 2.\n")
    rows = []
    for r in liq.itertuples():
        rows.append([r.futures_area, r.reference,
                     " / ".join(num(float(x), 2) if x == x else "ND"
                                for x in [r.ratio_month, r.ratio_quarter, r.ratio_year]),
                     f"{r.score_month} · {r.score_quarter} · {r.score_year}", f"**{r.gate4_liquidity_verdict}**"])
    L.append(md_table(["Market", "SE3 reference", "Ratio Month / Quarter / Year", "Scores", "Verdict"], rows))
    L.append("\nRead with the caveats of the liquidity report: the SE3 reference is still open (zonal EPAD on EEX "
             "vs Nordic system contract, Q-C3), LT trades only on Euronext in lots (ND until converted), and "
             "exchange volume leaves out OTC trading.\n")

    L.append("### 6.2 Back-test EV (reported, not scored), s = 40%\n")
    L.append("r_y = (CR_y / CR_y−1)·(1 + g_y) − 1 − s·g_y / CR_y−1, g_y = P_y / P_y−1 − 1. Contract year y is struck "
             "on year y−1 (non-negative-hours capture rate, the wind strike variant). EV = mean over contract years "
             "2020–2025. 2022 excluded removes contract years 2022 and 2023. Contract year 2026 is not complete "
             "and is not included.\n")
    ev = backtest_ev(screen)
    rows = [[r.zone, pct(r.ev_in, 1), pct(r.ev_out, 1), pct(r.worst_in, 1), pct(r.worst_out, 1),
             f"{r.n_in} / {r.n_out}"] for r in ev.itertuples()]
    L.append(md_table(["Zone", "EV, 2022 in", "EV, 2022 out", "Worst year, 2022 in", "Worst year, 2022 out",
                       "Contract years (in / out)"], rows))
    L.append("\nThese EVs include contract year 2021 (+50% to +170% after prices rose) and leave out volume risk and "
             "the battery. They are not a profitability estimate.\n")

    # ---------------- 7. Data notes
    L.append("## 7. Data behind the NDs\n")
    nd = monthly[monthly.capture_rate_wind_onshore.isna() & (monthly.year >= 2019)]
    rows = []
    for (z, y), g in nd.groupby(["zone", "year"]):
        rows.append([z, y, len(g), ", ".join(m[5:] for m in g.month)])
    L.append("Months with no capture rate (98% rule):\n")
    L.append(md_table(["Zone", "Year", "Months", "Which"], rows))
    L.append("\n- **NL and DE-LU, November 2026**: day-ahead prices for 21 Nov are missing in the raw download "
             "(97% of hours, below 98%). Their recent window has 11 of 12 months, still above the minimum of 9. "
             "A re-download should close it.")
    L.append("- **LT August 2019**: onshore wind below 98% of hours in that month (already in MV's run).")
    L.append("- **IT-CALA 2019–2020**: the zone did not exist (created 1 Jan 2021). Expected, not a gap.")
    L.append("- **IT-CSUD Oct 2025, IT-SARD Jul 2024, PL 2019, ES Apr 2025**: as in the v1 hand-off. The first "
             "three are download gaps (ENTSO-E has the data); ES April is the 28 Apr blackout. Under the monthly "
             "rules each costs only its months, so no zone is ND any more.")
    L.append("- **15-minute prices**: from 1 Oct 2025 the native spread uses quarter-hours, which raises it by "
             "about 5–10% over the hourly version (v1 hand-off §4b). The recent window now has 11 quarter-hour "
             "months of 12, so the spread comparison against older months is not like for like. No score is near "
             "its limit.\n")

    L.append("## 8. Questions for MV\n")
    L.append("- **Q-C7.** Re-download the four gaps (NL and DE-LU 21 Nov 2026 prices, IT-CSUD Oct 2025, IT-SARD "
             "Jul 2024, PL 2019 wind)? Only the 2019–2025 ones touch the data lock.")
    L.append("- **Q-C8.** The recent window now runs Dec 2025 to Nov 2026 and moves every month. Fix it at the "
             "data-lock month for the 11 Dec visit, or let it move?")
    L.append("- **Q-C9.** With 2026 in, every zone passes Gate 2 on both settings. Is that the intended outcome of "
             "\"no worse than SE3\" (see Q-F9), or should an absolute floor be added?")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k in ["monthly", "vs-se3", "verdicts", "previous", "screen", "liquidity", "out"]:
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    Path(a.out).write_text(build(a))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
