"""Gate 2 and Gate 4 tables under the PW04 rules as one Markdown hand-off; wording in templates/gate2_pw04_tables_report.md."""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from string import Template

import numpy as np
import pandas as pd

from metrics.gate2_monthly import CRISIS_YEAR, TREND_FLAG_PTS_PER_YEAR, below_trend_flag, margins
from metrics.gate2_verdict import CONTRACT_YEARS, MIN_CONTRACT_YEARS, backtest_returns

REPORT_TEMPLATE = Path(__file__).with_name("templates") / "gate2_pw04_tables_report.md"
SINGLE_ZONE = ["SE3", "NL", "DE-LU", "ES", "PL", "LT"]
QUARTER_HOUR_START = "2025-10"   # day-ahead prices are 15-minute from 1 Oct 2025
CR = "capture_rate_wind_onshore"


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


def trend_cell(t):
    return num(t, 1, True) + (" flag" if below_trend_flag(t) else "")


def backtest_ev(screen: pd.DataFrame, zones: list[str]) -> pd.DataFrame:
    """Back-test EV per zone (s = 40 %), with and without contract years 2022 and 2023."""
    rows = []
    for z in zones:
        all_r = backtest_returns(screen[screen.zone == z].set_index("year").sort_index())
        r = all_r.dropna()
        out = r[~r.index.isin([CRISIS_YEAR, CRISIS_YEAR + 1])]
        rows.append({"zone": z, "ev_in": r.mean(), "n_in": len(r), "ev_out": out.mean(), "n_out": len(out),
                     "worst_in": r.min(), "worst_out": out.min(), "r2021": all_r.get(2021, np.nan)})
    return pd.DataFrame(rows)


def nd_reason(r) -> str:
    if pd.isna(r.price_mean_eur_mwh):
        return "price"
    return "low P" if r.flag_low_baseload in (True, "True") else "wind"


def build(a) -> str:
    monthly = pd.read_csv(a.monthly)
    yearly = pd.read_csv(a.yearly)
    comp = pd.read_csv(a.vs_se3, keep_default_na=False, na_values=[""])
    comp["score"] = comp["score"].astype(str)
    prev_comp = pd.read_csv(a.previous_vs_se3, keep_default_na=False, na_values=[""])
    ver = pd.read_csv(a.verdicts, dtype=str)
    prev = pd.read_csv(a.previous, dtype=str)
    screen = pd.read_csv(a.screen)
    liq = pd.read_csv(a.liquidity, dtype=str)

    first, last = monthly["month"].min(), monthly["month"].max()
    rec = get(comp, "NL", "capture_rate", "recent", "included")
    rec_first, rec_last = rec.first_month, rec.last_month
    months = [str(p) for p in pd.period_range(rec_first, rec_last, freq="M")]

    it_energy = (monthly[monthly.zone.str.startswith("IT-")].groupby("zone")
                 .energy_wind_onshore_gwh.sum().sort_values(ascending=False) / 1000)
    italy_ref, italy_next = it_energy.index[0], it_energy.index[1]
    italy_others = [z for z in it_energy.index if z != italy_ref]
    zones = SINGLE_ZONE + [italy_ref] + italy_others
    country = {z: z for z in SINGLE_ZONE} | {italy_ref: f"IT ({italy_ref})"}

    def verdict(z, crisis):
        return ver[(ver.zone == z) & (ver.crisis_2022 == crisis)].gate2_verdict.iloc[0]

    # 1. Summary
    rows = []
    for z, name in country.items():
        cr_r = get(comp, z, "capture_rate", "recent", "included")
        cr_h = get(comp, z, "capture_rate", "historical", "included")
        cr_hx = get(comp, z, "capture_rate", "historical", "excluded")
        sp_r = get(comp, z, "spread_4h", "recent", "included")
        sp_h = get(comp, z, "spread_4h", "historical", "included")
        trend = cr_h.own_trend_pts_per_year
        tr = (f"**{trend:+.1f} (flag)**" if cr_h.flag_falling_trend in (True, "True")
              else num(trend, 1, True))
        v = f"**{verdict(z, 'included')}** / **{verdict(z, 'excluded')}**"
        if z == "SE3":
            rows.append([name, "benchmark", "benchmark", "benchmark", tr, f"{sp_r.score} / {sp_h.score}", v])
            continue
        rows.append([
            name,
            f"{pct(cr_r.share_at_least_as_good)} ({cr_r.score}) · better {pct(cr_r.share_better)}, "
            f"{pct(cr_r.mean_margin_pct / 100, 1, True)}",
            f"{pct(cr_h.share_at_least_as_good)} ({cr_h.score}) · better {pct(cr_h.share_better)}",
            f"{pct(cr_hx.share_at_least_as_good)} ({cr_hx.score})",
            tr, f"{sp_r.score} / {sp_h.score}", v,
        ])
    summary_table = md_table(["Country (zone)", "CR recent: at least as good (score) · better, mean margin",
                              "CR historical, 2022 in", "CR historical, 2022 out", "Own CR trend (pts/yr)",
                              "Spread score recent / historical", "Gate 2 (2022 in / out)"], rows)

    rows = []
    for z in italy_others:
        v = ver[(ver.zone == z) & (ver.crisis_2022 == "included")].iloc[0]
        rows.append([z, v.capture_rate_recent, v.capture_rate_historical, v.spread_4h_recent,
                     v.spread_4h_historical, f"**{v.gate2_verdict}** / **{verdict(z, 'excluded')}**"])
    italy_table = md_table(["Zone", "CR recent", "CR historical", "Spread recent", "Spread historical",
                            "Gate 2 (2022 in / out)"], rows)

    # Changes against the previous run
    m = ver.merge(prev, on=["zone", "crisis_2022"], suffixes=("", "_prev"))
    score_cols = ["capture_rate_recent", "capture_rate_historical", "spread_4h_recent", "spread_4h_historical"]
    rows, changed = [], {}
    for col in score_cols + ["gate2_verdict"]:
        d = m[m[col] != m[col + "_prev"]]
        changed[col] = sorted(set(d.zone))
        for (zone, v_old, v_new), g in d.groupby(["zone", col + "_prev", col]):
            rows.append([zone, col, " and ".join(sorted(g.crisis_2022)), v_old, v_new])
    flags_changed = []
    for z in zones:
        old = get(prev_comp, z, "capture_rate", "historical", "included")
        new = get(comp, z, "capture_rate", "historical", "included")
        if old is None or new is None:
            rows.append([z, "own CR trend (pts/yr)", "included",
                         "no row" if old is None else trend_cell(old.own_trend_pts_per_year),
                         "no row" if new is None else trend_cell(new.own_trend_pts_per_year)])
            continue
        t_old, t_new = old.own_trend_pts_per_year, new.own_trend_pts_per_year
        f_old, f_new = below_trend_flag(t_old), below_trend_flag(t_new)
        if f_old != f_new:
            flags_changed.append(f"{z} {'gains' if f_new else 'loses'}")
        if f_old != f_new or abs(t_new - t_old) >= 0.5 or pd.isna(t_old) != pd.isna(t_new):
            rows.append([z, "own CR trend (pts/yr)", "included", trend_cell(t_old), trend_cell(t_new)])
    prev_last = prev_comp["last_month"].max()
    change_table = (md_table(["Zone", "Field", "2022 setting", f"To {prev_last}", f"To {last}"], rows)
                    if rows else "No score, verdict or trend flag changed.")

    cr_changed = sorted(set(changed["capture_rate_recent"]) | set(changed["capture_rate_historical"]))
    lines = ["Capture-rate scores changed for " + ", ".join(cr_changed) + "." if cr_changed
             else "No capture-rate score changed."]
    for crisis in ("included", "excluded"):
        counts = ver[ver.crisis_2022 == crisis].gate2_verdict.value_counts()
        lines.append(f"2022 {crisis}: " + ", ".join(f"{n} {v}" for v, n in counts.items()) + ".")
    sp = [get(comp, z, "spread_4h", "recent", "included") for z in changed["spread_4h_recent"]]
    if sp:
        lines.append("Months of the recent window with the spread at least as good as SE3, where that score "
                     "changed: " + ", ".join(f"{r.zone} {round(r.share_at_least_as_good * r.n_months)} of "
                                             f"{int(r.n_months)}" for r in sp) + ".")
    if flags_changed:
        lines.append("Falling-trend flag: " + ", ".join(flags_changed) + " it.")
    change_summary = " ".join(lines)

    # 2. Capture rate, recent window, and margin against SE3
    wide = monthly.pivot(index="zone", columns="month", values=CR)
    cr_table = md_table(["Zone"] + [mo[2:] for mo in months],
                        [[z] + [num(wide.loc[z, mo], 2) for mo in months] for z in zones])
    marg = margins(monthly, CR, "points").pivot(index="zone", columns="month", values="margin_pct")
    marg = marg.reindex(index=zones, columns=months)
    margin_table = md_table(["Zone"] + [mo[2:] for mo in months],
                            [[z] + [num(marg.loc[z, mo], 0, True) for mo in months] for z in zones[1:]])

    # 3. Capture rate by year, over all the year's hours
    years = sorted(yearly.year.unique())
    yv = yearly.set_index(["zone", "year"])
    part = yearly[yearly.part_year].drop_duplicates("year").set_index("year")
    head = [f"{y} ({pd.Period(part.loc[y, 'first_month']).strftime('%b')}–"
            f"{pd.Period(part.loc[y, 'last_month']).strftime('%b')})" if y in part.index else str(y)
            for y in years]
    rows, nd = [], []
    for z in zones:
        cells = []
        for y in years:
            r = yv.loc[(z, y)]
            cells.append(num(r[CR], 3) if pd.notna(r[CR]) else "ND")
            if pd.isna(r[CR]):
                why = ("mean price below 5 EUR/MWh" if r.flag_low_baseload
                       else f"price on {num(r.coverage_price_pct, 0)}% of hours" if r.coverage_price_pct < 98
                       else "wind data on fewer than 98% of hours")
                nd.append(f"{z} {y} ({why})")
        cells.append(num(get(comp, z, "capture_rate", "historical", "included").own_trend_pts_per_year, 1, True))
        rows.append([z] + cells)
    hist_table = md_table(["Zone"] + head + ["Own trend (pts/yr)"], rows)
    yearly_note = "".join(
        f" {y} is a part year: {pd.Period(part.loc[y, 'first_month']).strftime('%B')} to "
        f"{pd.Period(part.loc[y, 'last_month']).strftime('%B')} {y}, the complete months in the data."
        for y in part.index).strip()
    if nd:
        yearly_note += " ND: " + "; ".join(nd) + "."

    # 4. Spread
    wsp = monthly.pivot(index="zone", columns="month", values="spread_4h_eur_mwh")
    spread_table = md_table(["Zone"] + [mo[2:] for mo in months],
                            [[z] + [num(wsp.loc[z, mo], 0) for mo in months] for z in zones])

    # 5. Full comparison
    rows = []
    for z in zones[1:]:
        for ind in ["capture_rate", "spread_4h"]:
            for w in ["recent", "historical"]:
                for c in ["included", "excluded"]:
                    r = get(comp, z, ind, w, c)
                    if r is None:
                        continue
                    rows.append([z, ind, w, c, int(r.n_months), pct(r.share_at_least_as_good),
                                 pct(r.share_better), num(r.mean_margin_when_better_pct, 1, True),
                                 num(r.mean_margin_when_worse_pct, 1, True),
                                 num(r.trend_pts_per_year, 1, True) if w == "historical" else "", r.score])
    full_table = md_table(["Zone", "Indicator", "Window", "2022", "Months", "At least", "Better",
                           "Margin better", "Margin worse", "Trend vs SE3 (%/yr)", "Score"], rows)

    # 6. Gate 4
    rows = []
    for r in liq.itertuples():
        rows.append([r.futures_area, r.reference,
                     " / ".join(num(float(x), 2) if x == x else "ND"
                                for x in [r.ratio_month, r.ratio_quarter, r.ratio_year]),
                     f"{r.score_month} · {r.score_quarter} · {r.score_year}", f"**{r.gate4_liquidity_verdict}**"])
    liq_table = md_table(["Market", "SE3 reference", "Ratio Month / Quarter / Year", "Scores", "Verdict"], rows)

    min_in, min_out = MIN_CONTRACT_YEARS, MIN_CONTRACT_YEARS - 2
    ev = backtest_ev(screen, zones)
    rows = [[r.zone, pct(r.ev_in, 1) + ("\\*" if r.n_in < min_in else ""),
             pct(r.ev_out, 1) + ("\\*" if r.n_out < min_out else ""),
             pct(r.worst_in, 1), pct(r.worst_out, 1), f"{r.n_in} / {r.n_out}"] for r in ev.itertuples()]
    ev_table = md_table(["Zone", "EV, 2022 in", "EV, 2022 out", "Worst year, 2022 in", "Worst year, 2022 out",
                         "Contract years (in / out)"], rows)

    # 7. NDs
    nd = monthly[monthly[CR].isna()].copy()
    nd["reason"] = [nd_reason(r) for r in nd.itertuples()]
    rows = [[z, y, reason, len(g), ", ".join(mo[5:] for mo in g.month)]
            for (z, y, reason), g in nd.groupby(["zone", "year", "reason"])]
    nd_table = md_table(["Zone", "Year", "Reason", "Months", "Which"], rows)

    return Template(REPORT_TEMPLATE.read_text(encoding="utf-8")).substitute(
        date=a.date, n_zones=monthly.zone.nunique(), first=first, last=last,
        rec_first=rec_first, rec_last=rec_last,
        summary_table=summary_table, italy_table=italy_table,
        italy_ref=italy_ref, italy_ref_twh=f"{it_energy.iloc[0]:.1f}",
        italy_next=italy_next, italy_next_twh=f"{it_energy.iloc[1]:.1f}",
        trend_flag=f"{TREND_FLAG_PTS_PER_YEAR:+.0f}".replace("-", "−"),
        prev_last=prev_last, change_table=change_table, change_summary=change_summary,
        cr_table=cr_table, margin_table=margin_table,
        hist_table=hist_table, yearly_note=yearly_note, yearly_file=Path(a.yearly).name,
        spread_table=spread_table, qh_months=sum(mo >= QUARTER_HOUR_START for mo in months), n_recent=len(months),
        full_table=full_table, liq_file=Path(a.liquidity).name, liq_table=liq_table,
        contract_years=f"{CONTRACT_YEARS[0]}–{CONTRACT_YEARS[-1]}", ev_table=ev_table,
        min_in=f"{min_in} of {len(CONTRACT_YEARS)}", min_out=f"{min_out} of {len(CONTRACT_YEARS) - 2}",
        r2021_range=f"{pct(ev.r2021.min(), 0, True)} to {pct(ev.r2021.max(), 0, True)}",
        nd_table=nd_table,
        notes=Path(a.notes).read_text(encoding="utf-8").strip() if a.notes else "None.",
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ["monthly", "yearly", "vs-se3", "verdicts", "previous", "previous-vs-se3", "screen", "liquidity", "out"]:
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--notes", help="Markdown with this run's hand-written notes and questions")
    ap.add_argument("--date", default=dt.date.today().strftime("%d %b %Y"))
    a = ap.parse_args(argv)
    Path(a.out).write_text(build(a), encoding="utf-8")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
