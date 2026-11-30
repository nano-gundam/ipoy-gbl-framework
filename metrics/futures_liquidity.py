"""Futures liquidity per screen market for Gate 4 (PW04-CD-01, part B).

    python -m metrics.futures_liquidity --archive ~/data/ipoy/power_futures.sqlite

Method, decisions and caveats: templates/futures_liquidity_report.md, filled on every run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from string import Template

import pandas as pd

from metrics.forward_prices import _connect, problem_runs

SCHEMA_VERSION = "futures-liquidity-0.1"
DEFAULT_OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "indicators"
REPORT_TEMPLATE = Path(__file__).with_name("templates") / "futures_liquidity_report.md"

# working version: screen market -> futures area
FUTURES_AREA_OF = {
    "SE3": "SE3", "NL": "NL", "DE-LU": "DE", "ES": "ES", "PL": "PL", "LT": "LT",
    **{z: "IT" for z in ("IT-NORD", "IT-CNOR", "IT-CSUD", "IT-SUD", "IT-CALA", "IT-SICI", "IT-SARD")},
}
REFERENCE_AREAS = {"NORDIC": "Nordic system price (SE3 reference, not a screen market)"}
SE3_REFERENCES = {"ratio_to_se3_zonal": "SE3", "ratio_to_nordic_system": "NORDIC"}
EEX_AREAS = ("SE3", "NORDIC", "NL", "DE", "ES", "IT", "PL")
EURONEXT_ONLY_AREAS = ("LT",)
MAIN_PRODUCT = "Base"
MATURITIES = ("Month", "Quarter", "Year")
WINDOW = "window"
HEADLINE_ORDER = ("DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL")

KEY = ["futures_area", "source", "product", "maturity_type", "view"]
COLUMNS = [
    "futures_area", "source", "role", "product", "maturity_type", "view", "period",
    "period_first_date", "period_last_date", "trade_dates", "days_traded", "share_days_traded",
    "total_mwh", "avg_daily_mwh_all_days", "avg_daily_mwh_traded_days",
    "ratio_to_se3_zonal", "ratio_to_nordic_system",
    "contracts_listed", "rows", "volume_null_rows", "volume_zero_rows",
    "avg_open_interest_mwh", "last_open_interest_mwh", "oi_null_rows",
]
PEAK_COLUMNS = [c for c in COLUMNS if not c.startswith("ratio_")]


def read_archive(archive: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, list[str]]]:
    """EEX observations for the areas used here, the run log, and trade dates per source."""
    areas = EEX_AREAS + EURONEXT_ONLY_AREAS
    sql = f"""
        SELECT source, trade_date, bidding_zone AS futures_area, zone_kind, product,
               maturity_type, delivery_label, volume_mwh, open_interest_mwh
        FROM observations
        WHERE bidding_zone IN ({",".join("?" * len(areas))})
    """
    with _connect(archive) as conn:
        obs = pd.read_sql_query(sql, conn, params=list(areas))
        runs = pd.read_sql_query("SELECT source, started_at_utc, status, units_failed FROM runs", conn)
        days = pd.read_sql_query("SELECT DISTINCT source, trade_date FROM observations", conn)
    by_source = {s: sorted(g["trade_date"]) for s, g in days.groupby("source")}
    return obs, runs, by_source


def common_periods(obs: pd.DataFrame, areas=EEX_AREAS) -> pd.DataFrame:
    """Rows whose delivery period is listed, that trade date, by every area in ``areas``
    that has rows for that product and maturity type on that date."""
    sub = obs[obs["futures_area"].isin(areas)]
    keys = ["product", "maturity_type", "trade_date"]
    n_areas = sub.groupby(keys)["futures_area"].nunique().rename("n_areas")
    n_listing = sub.groupby(keys + ["delivery_label"])["futures_area"].nunique().rename("n_listing")
    both = n_listing.reset_index().merge(n_areas.reset_index(), on=keys)
    common = both.loc[both["n_listing"] == both["n_areas"], keys + ["delivery_label"]]
    return sub.merge(common, on=keys + ["delivery_label"], how="inner")


def daily(obs: pd.DataFrame) -> pd.DataFrame:
    """One row per area x source x product x maturity x view x trade date."""
    o = obs.assign(
        is_null=obs["volume_mwh"].isna(), is_zero=obs["volume_mwh"].eq(0),
        traded=obs["volume_mwh"].gt(0), oi_null=obs["open_interest_mwh"].isna())
    return o.groupby(KEY + ["trade_date"], as_index=False).agg(
        volume_mwh=("volume_mwh", "sum"),
        traded=("traded", "any"),
        oi_mwh=("open_interest_mwh", lambda v: v.sum(min_count=1)),
        contracts=("delivery_label", "nunique"),
        rows=("delivery_label", "size"),
        volume_null_rows=("is_null", "sum"), volume_zero_rows=("is_zero", "sum"),
        oi_null_rows=("oi_null", "sum"))


def with_periods(day: pd.DataFrame) -> pd.DataFrame:
    """Each daily row twice: under its calendar month and under the whole window."""
    return pd.concat([day.assign(period=day["trade_date"].str[:7]), day.assign(period=WINDOW)],
                     ignore_index=True)


def period_table(day: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily rows to one row per KEY x period."""
    d = with_periods(day).sort_values("trade_date")
    g = d.groupby(KEY + ["period"])
    out = g.agg(
        period_first_date=("trade_date", "min"), period_last_date=("trade_date", "max"),
        trade_dates=("trade_date", "nunique"), days_traded=("traded", "sum"),
        total_mwh=("volume_mwh", "sum"), rows=("rows", "sum"),
        volume_null_rows=("volume_null_rows", "sum"), volume_zero_rows=("volume_zero_rows", "sum"),
        avg_open_interest_mwh=("oi_mwh", "mean"), oi_null_rows=("oi_null_rows", "sum"),
    ).reset_index()
    out["last_open_interest_mwh"] = g["oi_mwh"].apply(lambda s: s.iloc[-1]).to_numpy()
    out["share_days_traded"] = out["days_traded"] / out["trade_dates"]
    out["avg_daily_mwh_all_days"] = out["total_mwh"] / out["trade_dates"]
    out["avg_daily_mwh_traded_days"] = out["total_mwh"] / out["days_traded"].where(out["days_traded"] > 0)
    lab = with_periods(labels).groupby(KEY + ["period"])["delivery_label"].nunique()
    out["contracts_listed"] = out.set_index(KEY + ["period"]).index.map(lab).to_numpy()
    return out


def add_ratios(table: pd.DataFrame, day: pd.DataFrame) -> pd.DataFrame:
    """Total volume / the reference's total volume, over the trade dates both have rows.
    Empty where the reference traded nothing in the period (the ratio is undefined)."""
    keys = ["product", "maturity_type", "view", "trade_date"]
    p = with_periods(day)
    for col, ref in SE3_REFERENCES.items():
        r = p[p["futures_area"] == ref][keys + ["period", "volume_mwh"]]
        m = p.merge(r, on=keys + ["period"], suffixes=("", "_ref"), how="inner")
        s = m.groupby(KEY + ["period"])[["volume_mwh", "volume_mwh_ref"]].sum()
        ratio = s["volume_mwh"] / s["volume_mwh_ref"].where(s["volume_mwh_ref"] > 0)
        table[col] = table.set_index(KEY + ["period"]).index.map(ratio).to_numpy()
    return table


def liquidity_tables(obs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Main (Base, two views, ratios) and Peak (all listed, no ratios) tables, EEX only."""
    eex = obs[(obs["source"] == "EEX") & obs["maturity_type"].isin(MATURITIES)]
    base = eex[eex["product"] == MAIN_PRODUCT]
    parts = [base.assign(view="all_listed"), common_periods(base).assign(view="common_periods")]
    base_v = pd.concat(parts, ignore_index=True)
    base_day = daily(base_v)
    main = add_ratios(period_table(base_day, base_v), base_day)

    peak = eex[eex["product"] != MAIN_PRODUCT].assign(view="all_listed")
    peak_t = period_table(daily(peak), peak)
    return _finish(main, COLUMNS), _finish(peak_t, PEAK_COLUMNS)


def _finish(t: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    t["role"] = t["futures_area"].map(lambda a: "reference" if a in REFERENCE_AREAS else "screen")
    order = {m: i for i, m in enumerate(MATURITIES)}
    t = t.sort_values(["view", "futures_area", "product", "maturity_type", "period"],
                      key=lambda s: s.map(order) if s.name == "maturity_type" else s)
    for c in ("total_mwh", "avg_daily_mwh_all_days", "avg_daily_mwh_traded_days",
              "avg_open_interest_mwh", "last_open_interest_mwh"):
        t[c] = t[c].round(1)
    for c in ("share_days_traded", "ratio_to_se3_zonal", "ratio_to_nordic_system"):
        if c in t:
            t[c] = t[c].round(4)
    return t[columns].reset_index(drop=True)


def contract_dips(obs: pd.DataFrame) -> pd.Series:
    """Per area: trade dates where it lists fewer contracts than on both neighbouring dates."""
    n = obs.groupby(["futures_area", "trade_date"]).size().rename("n").reset_index()
    n = n.sort_values(["futures_area", "trade_date"])
    prev = n.groupby("futures_area")["n"].shift(1)
    nxt = n.groupby("futures_area")["n"].shift(-1)
    dip = n[(n["n"] < prev) & (n["n"] < nxt)]
    return dip.groupby("futures_area")["trade_date"].apply(list)


def coverage_table(obs: pd.DataFrame, runs: pd.DataFrame, by_source: dict[str, list[str]]) -> pd.DataFrame:
    """One row per screen market and reference area."""
    dips = contract_dips(obs)
    log_from = {s: g["started_at_utc"].min()[:10] for s, g in runs.groupby("source")}
    rows = []
    for zone, area in [*FUTURES_AREA_OF.items(), *((a, a) for a in REFERENCE_AREAS)]:
        sub = obs[obs["futures_area"] == area]
        sources = sorted(sub["source"].unique())
        main_src = "EEX" if "EEX" in sources else (sources[0] if sources else "")
        s = sub[sub["source"] == main_src]
        dates = sorted(s["trade_date"].unique())
        expected = [d for d in by_source.get(main_src, []) if dates and dates[0] <= d <= dates[-1]]
        missing = sorted(set(expected) - set(dates))
        bad = [r for r in problem_runs(runs, dt.date.fromisoformat(dates[0]), dt.date.fromisoformat(dates[-1]))
               if r["source"] == main_src and not r["covered_by"]] if dates else []
        notes = []
        if area == "IT":
            notes.append("one EEX IT futures market shared by the seven Italian zones")
        if zone == "DE-LU":
            notes.append("DE futures = DE-LU zone (label mapping only)")
        if area in EURONEXT_ONLY_AREAS:
            notes.append("Euronext EPAD only; volume in lots, not in MWh (separate table)")
        if area in ("SE3", "NORDIC") and "EURONEXT" in sources:
            notes.append("also on Euronext (lots, separate table); never added to EEX")
        if area in REFERENCE_AREAS:
            notes.append(REFERENCE_AREAS[area])
        rows.append({
            "zone": zone, "futures_area": area,
            "role": "reference" if area in REFERENCE_AREAS else "screen",
            "source": main_src, "other_sources": ";".join(x for x in sources if x != main_src),
            "has_futures_in_source": bool(len(s)),
            "products_listed": ";".join(sorted(s["product"].unique())),
            "maturities_listed": ";".join(m for m in ("Day", "Weekend", "Week", "Month", "Quarter", "Season", "Year")
                                          if m in set(s["maturity_type"])),
            "first_trade_date": dates[0] if dates else "", "last_trade_date": dates[-1] if dates else "",
            "trade_dates": len(dates), "missing_dates": len(missing),
            "missing_date_list": ";".join(missing),
            "contract_dip_dates": ";".join(dips.get(area, [])),
            "run_log_from": log_from.get(main_src, ""),
            "uncovered_problem_runs": ";".join(f"{r['started']} {r['status']}" for r in bad),
            "notes": "; ".join(notes),
        })
    return pd.DataFrame(rows)


def build(archive: Path) -> dict[str, pd.DataFrame | str]:
    obs, runs, by_source = read_archive(archive)
    main, peak = liquidity_tables(obs)
    return {"main": main, "peak": peak, "coverage": coverage_table(obs, runs, by_source),
            "data_date": by_source["EEX"][-1]}


def _md(frame: pd.DataFrame) -> str:
    rows = [frame.columns, ["---"] * frame.shape[1], *frame.itertuples(index=False)]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in rows)


def _num(v: float) -> str:
    return "" if pd.isna(v) else f"{v:,.0f}" if abs(v) >= 10 else f"{v:.3g}"


def headline(main: pd.DataFrame) -> pd.DataFrame:
    """Base, whole window, all listed: one row per area, Month / Quarter / Year side by side."""
    w = main[(main["period"] == WINDOW) & (main["view"] == "all_listed")]
    w = w.set_index(["futures_area", "maturity_type"])
    cells = {"days traded": ("share_days_traded", lambda v: f"{v:.0%}"),
             "avg MWh/day": ("avg_daily_mwh_all_days", _num),
             "÷ SE3 zonal": ("ratio_to_se3_zonal", _num),
             "÷ Nordic": ("ratio_to_nordic_system", _num)}
    rows = []
    for a in (x for x in HEADLINE_ORDER if x in w.index.get_level_values(0)):
        r = {"area": a + (" (reference)" if a in REFERENCE_AREAS else "")}
        for label, (col, f) in cells.items():
            r[label] = " / ".join(f(w.loc[(a, m), col]) if (a, m) in w.index else "" for m in MATURITIES)
        rows.append(r)
    return pd.DataFrame(rows)


def render_report(res: dict, names: dict[str, str], archive_name: str) -> str:
    """Fill the Markdown template with this run's numbers."""
    main, cov = res["main"], res["coverage"]
    w = main[main["period"] == WINDOW]
    listed = lambda s: ", ".join(s) or "none"
    gaps = cov[cov["missing_dates"] > 0]
    problems = cov[cov["uncovered_problem_runs"].fillna("") != ""]
    return Template(REPORT_TEMPLATE.read_text(encoding="utf-8")).substitute(
        built=f"{dt.datetime.now(dt.UTC):%Y-%m-%d %H:%M}", archive=archive_name, schema=SCHEMA_VERSION,
        first=w["period_first_date"].min(), last=w["period_last_date"].max(),
        n_days=int(w["trade_dates"].max()),
        main_file=names["main"], peak_file=names["peak"], coverage_file=names["coverage"],
        headline=_md(headline(main)),
        mapping=_md(cov.groupby("futures_area", sort=False)["zone"].apply(", ".join).reset_index()),
        run_log=cov.loc[cov["source"] == "EEX", "run_log_from"].min(),
        euronext=listed(cov.loc[cov["source"] == "EURONEXT", "zone"]),
        no_futures=listed(cov.loc[~cov["has_futures_in_source"], "zone"]),
        gaps=listed(f"{z} ({n})" for z, n in zip(gaps["zone"], gaps["missing_dates"])),
        problems=listed(f"{z}: {p}" for z, p in zip(problems["zone"], problems["uncovered_problem_runs"])),
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    res = build(args.archive.expanduser())
    d = res["data_date"]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    names = {}
    for name, stem in (("main", f"futures_liquidity_{d}"), ("peak", f"futures_liquidity_peak_{d}"),
                       ("coverage", f"futures_liquidity_coverage_{d}")):
        path = args.out_dir / f"{stem}.csv"
        res[name].to_csv(path, index=False)
        names[name] = path.name
        print(f"wrote {path} ({len(res[name])} rows)")
    report = args.out_dir / f"futures_liquidity_{d}_report.md"
    report.write_text(render_report(res, names, args.archive.name), encoding="utf-8")
    print(f"wrote {report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
