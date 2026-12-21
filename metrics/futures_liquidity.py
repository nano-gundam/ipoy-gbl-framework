"""Futures liquidity per screen market for Gate 4 (PW04-CD-01, part B).

    python -m metrics.futures_liquidity --archive ~/data/ipoy/power_futures.sqlite \
        --euronext-dir ~/data/ipoy/ipoy-euronext-collector/data/raw

Method, decisions and caveats: templates/futures_liquidity_report.md, filled on every run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from functools import lru_cache
from pathlib import Path
from string import Template

import pandas as pd

from harmonise.clock import MARKET_TZ
from metrics import thresholds
from metrics.forward_prices import _connect, is_final_euronext, problem_runs

SCHEMA_VERSION = "futures-liquidity-0.2"
DEFAULT_OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "indicators"
REPORT_TEMPLATE = Path(__file__).with_name("templates") / "futures_liquidity_report.md"

# working version: screen market -> futures area
FUTURES_AREA_OF = {
    "SE3": "SE3", "NL": "NL", "DE-LU": "DE", "ES": "ES", "PL": "PL", "LT": "LT",
    **{z: "IT" for z in ("IT-NORD", "IT-CNOR", "IT-CSUD", "IT-SUD", "IT-CALA", "IT-SICI", "IT-SARD")},
}
REFERENCE_AREAS = {"NORDIC": "Nordic system price (SE3 reference, not a screen market)"}
SE3_REFERENCES = {"ratio_to_se3_zonal": "SE3", "ratio_to_nordic_system": "NORDIC"}
# Every SE3 reference the verdict is given against: (exchange, futures area). Never combined.
VERDICT_REFERENCES = {"SE3": ("EEX", "SE3"), "NORDIC": ("EEX", "NORDIC"),
                      "EURONEXT_SE3": ("EURONEXT", "SE3"), "EURONEXT_NORDIC": ("EURONEXT", "NORDIC")}
EEX_AREAS = ("SE3", "NORDIC", "NL", "DE", "ES", "IT", "PL")
EURONEXT_ONLY_AREAS = ("LT",)
EURONEXT_AREAS = ("NORDIC", "SE3", "LT")
MAIN_PRODUCT = "Base"
# Rule values: config/thresholds_pw04.csv (meaning, status and source of each are there)
_T = thresholds.read("gate4", ["se3_reference", "pass_ratio", "conditional_ratio", "scored_products",
                               "euronext_lot_mw"])
# The reference that gives the Gate 4 verdict. The table still holds every reference, for comparison.
GATE4_REFERENCE = _T["se3_reference"]
if GATE4_REFERENCE not in VERDICT_REFERENCES:
    raise ValueError(f"gate4 se3_reference {GATE4_REFERENCE!r} is not one of {list(VERDICT_REFERENCES)}")
MATURITIES = _T["scored_products"]
EURONEXT_MATURITIES = ("Day", "Week", "Month", "Quarter", "Year")
ALL_MATURITIES = ("Day", "Weekend", "Week", "Month", "Quarter", "Season", "Year")
WINDOW = "window"
HEADLINE_ORDER = ("DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL")

READ_COLUMNS = ["source", "trade_date", "futures_area", "zone_kind", "product", "maturity_type",
                "delivery_label", "volume_mwh", "open_interest_mwh", "volume_lots",
                "open_interest_lots", "source_timestamp", "retrieved_at_utc"]
CONTRACT = ["futures_area", "zone_kind", "product", "maturity_type", "delivery_label", "trade_date"]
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
PASS_RATIO, COND_RATIO = _T["pass_ratio"], _T["conditional_ratio"]
LOT_MW = _T["euronext_lot_mw"]
LOTS_COLUMNS = [c.replace("_mwh", "_lots") for c in PEAK_COLUMNS]
LOTS_COLUMNS.insert(LOTS_COLUMNS.index("total_lots") + 1, "total_mwh")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def read_archive(archive: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Observations for the areas used here, and the collector's run log."""
    areas = EEX_AREAS + EURONEXT_ONLY_AREAS
    sql = f"""
        SELECT {", ".join(c if c != "futures_area" else "bidding_zone AS futures_area" for c in READ_COLUMNS)}
        FROM observations
        WHERE bidding_zone IN ({",".join("?" * len(areas))})
    """
    with _connect(archive) as conn:
        obs = pd.read_sql_query(sql, conn, params=list(areas))
        runs = pd.read_sql_query("SELECT source, started_at_utc, status, units_failed FROM runs", conn)
    return obs, runs


def read_euronext_csvs(raw_dir: Path) -> pd.DataFrame:
    """Every ``<year>/<stamp>_euronext.csv`` snapshot under the collector's ``data/raw``."""
    files = sorted(Path(raw_dir).glob("*/*_euronext.csv"))
    if not files:
        raise FileNotFoundError(f"no Euronext snapshots under {raw_dir}")
    wanted = {"bidding_zone" if c == "futures_area" else c for c in READ_COLUMNS}
    frames = [pd.read_csv(f, usecols=lambda c: c in wanted, dtype={"source_timestamp": str})
              for f in files]
    return pd.concat(frames, ignore_index=True).rename(columns={"bidding_zone": "futures_area"})


def euronext_final(eu: pd.DataFrame, last_date: str) -> pd.DataFrame:
    """One reading per Euronext contract and trade date: the latest of the session's final ones."""
    eu = eu[eu["futures_area"].isin(EURONEXT_AREAS) & (eu["trade_date"] <= last_date)]
    eu = eu[is_final_euronext(eu.reset_index(drop=True)).to_numpy()]
    order = eu.assign(_s=eu["source_timestamp"].fillna(""), _r=eu["retrieved_at_utc"].fillna(""))
    return (order.sort_values(["_s", "_r"]).drop_duplicates(CONTRACT, keep="last")
            .drop(columns=["_s", "_r"]).reset_index(drop=True))


@lru_cache(maxsize=None)
def delivery_hours(maturity: str, label: str) -> int:
    """Hours in a contract's delivery period on the exchange clock (CET/CEST), so a period with
    the March clock change is one hour short and one with the October change one hour long.
    Labels: Day ``2026-09-19``, Week ``W38-2026`` (ISO week), Month ``Dec-2026``,
    Quarter ``Q1-2027``, Year ``Cal-2027``. Any other label stops the run."""
    pattern = {"Day": r"(\d{4})-(\d{2})-(\d{2})", "Week": r"W(\d{2})-(\d{4})",
               "Month": "(" + "|".join(MONTHS) + r")-(\d{4})", "Quarter": r"Q([1-4])-(\d{4})",
               "Year": r"Cal-(\d{4})"}.get(maturity)
    m = re.fullmatch(pattern, label) if pattern else None
    if not m:
        raise ValueError(f"cannot read the delivery period of {maturity} {label!r}")
    g = m.groups()
    if maturity == "Day":
        start, step = pd.Timestamp(label), pd.DateOffset(days=1)
    elif maturity == "Week":
        start, step = pd.Timestamp(dt.date.fromisocalendar(int(g[1]), int(g[0]), 1)), pd.DateOffset(days=7)
    elif maturity == "Month":
        start, step = pd.Timestamp(int(g[1]), MONTHS.index(g[0]) + 1, 1), pd.DateOffset(months=1)
    elif maturity == "Quarter":
        start, step = pd.Timestamp(int(g[1]), 3 * int(g[0]) - 2, 1), pd.DateOffset(months=3)
    else:
        start, step = pd.Timestamp(int(g[0]), 1, 1), pd.DateOffset(years=1)
    span = (start + step).tz_localize(MARKET_TZ) - start.tz_localize(MARKET_TZ)
    return int(span / pd.Timedelta(hours=1))


def euronext_mwh(eu: pd.DataFrame) -> pd.DataFrame:
    """Fill the Euronext MWh columns: lots x lot size (MW) x hours in the delivery period."""
    hours = [delivery_hours(m, l) for m, l in zip(eu["maturity_type"], eu["delivery_label"])]
    mwh = pd.Series(hours, index=eu.index, dtype=float) * LOT_MW
    return eu.assign(volume_mwh=eu["volume_lots"] * mwh, open_interest_mwh=eu["open_interest_lots"] * mwh)


def in_unit(frame: pd.DataFrame, unit: str) -> pd.DataFrame:
    return frame.rename(columns={f"volume_{unit}": "volume", f"open_interest_{unit}": "oi"})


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
    o = obs.assign(is_null=obs["volume"].isna(), is_zero=obs["volume"].eq(0),
                   traded=obs["volume"].gt(0), oi_null=obs["oi"].isna())
    return o.groupby(KEY + ["trade_date"], as_index=False).agg(
        volume=("volume", "sum"),
        traded=("traded", "any"),
        oi=("oi", lambda v: v.sum(min_count=1)),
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
        total_mwh=("volume", "sum"), rows=("rows", "sum"),
        volume_null_rows=("volume_null_rows", "sum"), volume_zero_rows=("volume_zero_rows", "sum"),
        avg_open_interest_mwh=("oi", "mean"), oi_null_rows=("oi_null_rows", "sum"),
    ).reset_index()
    out["last_open_interest_mwh"] = g["oi"].apply(lambda s: s.iloc[-1]).to_numpy()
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
        r = p[p["futures_area"] == ref][keys + ["period", "volume"]]
        m = p.merge(r, on=keys + ["period"], suffixes=("", "_ref"), how="inner")
        s = m.groupby(KEY + ["period"])[["volume", "volume_ref"]].sum()
        ratio = s["volume"] / s["volume_ref"].where(s["volume_ref"] > 0)
        table[col] = table.set_index(KEY + ["period"]).index.map(ratio).to_numpy()
    return table


def liquidity_tables(eex: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Main (Base, two views, ratios) and Peak (all listed, no ratios) tables in MWh."""
    eex = in_unit(eex[eex["maturity_type"].isin(MATURITIES)], "mwh")
    base = eex[eex["product"] == MAIN_PRODUCT]
    parts = [base.assign(view="all_listed"), common_periods(base).assign(view="common_periods")]
    base_v = pd.concat(parts, ignore_index=True)
    base_day = daily(base_v)
    main = add_ratios(period_table(base_day, base_v), base_day)

    peak = eex[eex["product"] != MAIN_PRODUCT].assign(view="all_listed")
    return _finish(main, COLUMNS), _finish(period_table(daily(peak), peak), PEAK_COLUMNS)


def lots_table(eu: pd.DataFrame) -> pd.DataFrame:
    """Euronext final readings in lots, all listed, no ratios; total volume also in MWh."""
    eu = eu[eu["maturity_type"].isin(EURONEXT_MATURITIES)].assign(view="all_listed")
    lots, mwh = in_unit(eu, "lots"), in_unit(eu, "mwh")
    t = _finish(period_table(daily(lots), lots), PEAK_COLUMNS)
    m = _finish(period_table(daily(mwh), mwh), PEAK_COLUMNS)
    t = t.rename(columns={c: c.replace("_mwh", "_lots") for c in PEAK_COLUMNS})
    t["total_mwh"] = m["total_mwh"]
    return t[LOTS_COLUMNS]


COMMON_DATES_COLUMNS = ["futures_area", "source", "product", "maturity_type", "period_first_date",
                        "period_last_date", "trade_dates", "days_traded", "total_mwh", "max_trades"]


def lots_traded(eex: pd.DataFrame, eu: pd.DataFrame) -> pd.DataFrame:
    """Lots traded per area, exchange, scored maturity and trade date, Base. Every trade is at
    least one lot (1 MW over the delivery period on both exchanges), so this is the most trades
    there could have been. EEX lots = MWh / hours in the delivery period."""
    eex = eex[(eex["product"] == MAIN_PRODUCT) & eex["maturity_type"].isin(MATURITIES)]
    eu = eu[(eu["product"] == MAIN_PRODUCT) & eu["maturity_type"].isin(MATURITIES)]
    hours = pd.Series([delivery_hours(m, l) for m, l in zip(eex["maturity_type"], eex["delivery_label"])],
                      index=eex.index, dtype=float)
    both = pd.concat([eex.assign(lots=eex["volume_mwh"] / hours), eu.assign(lots=eu["volume_lots"])])
    return both.groupby(["futures_area", "source", "maturity_type", "trade_date"], as_index=False)["lots"].sum()


def common_dates_table(day: pd.DataFrame, lots: pd.DataFrame) -> pd.DataFrame:
    """Base volume per area, exchange and scored maturity over the trade dates both exchanges
    have, so EEX and Euronext totals cover the same days: in MWh, and in lots as ``max_trades``
    (no source publishes trade counts). ``day`` from ``scored_daily``, ``lots`` from ``lots_traded``."""
    dates = set(day.loc[day["source"] == "EEX", "trade_date"]) & set(day.loc[day["source"] == "EURONEXT", "trade_date"])
    d = day[day["trade_date"].isin(dates)]
    keys = ["futures_area", "source", "maturity_type"]
    d = d.merge(lots, on=keys + ["trade_date"], how="left", validate="one_to_one")
    t = d.groupby(keys[:2] + ["product", "maturity_type"], as_index=False).agg(
        period_first_date=("trade_date", "min"), period_last_date=("trade_date", "max"),
        trade_dates=("trade_date", "nunique"), days_traded=("traded", "sum"), total_mwh=("volume", "sum"),
        max_trades=("lots", "sum"))
    t["total_mwh"] = t["total_mwh"].round(1)
    t["max_trades"] = t["max_trades"].round(0).astype(int)
    order = {m: i for i, m in enumerate(ALL_MATURITIES)}
    t = t.sort_values(["source", "futures_area", "maturity_type"],
                      key=lambda s: s.map(order) if s.name == "maturity_type" else s)
    return t[COMMON_DATES_COLUMNS].reset_index(drop=True)


def _finish(t: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    t["role"] = t["futures_area"].map(lambda a: "reference" if a in REFERENCE_AREAS else "screen")
    order = {m: i for i, m in enumerate(ALL_MATURITIES)}
    t = t.sort_values(["view", "futures_area", "product", "maturity_type", "period"],
                      key=lambda s: s.map(order) if s.name == "maturity_type" else s)
    for c in ("total_mwh", "avg_daily_mwh_all_days", "avg_daily_mwh_traded_days",
              "avg_open_interest_mwh", "last_open_interest_mwh"):
        t[c] = t[c].round(1)
    for c in ("share_days_traded", "ratio_to_se3_zonal", "ratio_to_nordic_system"):
        if c in t:
            t[c] = t[c].round(4)
    return t[columns].reset_index(drop=True)


def score_ratio(r: float) -> str:
    """Volume ratio to SE3 -> 2 / 1 / 0, ND when it could not be measured."""
    if pd.isna(r):
        return "ND"
    return "2" if r >= PASS_RATIO else "1" if r >= COND_RATIO else "0"


def market_verdict(scores: dict[str, str]) -> str:
    """Deal breaker: FAIL if Year and Quarter both score 0; PASS if all score 2."""
    if scores.get("Year") == "0" and scores.get("Quarter") == "0":
        return "FAIL"
    return "PASS" if all(scores.get(m) == "2" for m in MATURITIES) else "CONDITIONAL"


REFERENCE_LABELS = {"SE3": "SE3 zonal", "NORDIC": "Nordic system",
                    "EURONEXT_SE3": "Euronext SE3 EPAD", "EURONEXT_NORDIC": "Euronext Nordic system"}


def liquidity_reason(ratios: dict, scores: dict, verdict: str, reference: str) -> str:
    """The verdict in plain words: what makes it FAIL, every product that makes it CONDITIONAL,
    or what makes it PASS."""
    of = REFERENCE_LABELS[reference]
    pct = thresholds.pct_text
    if verdict == "FAIL":
        return (f"Year and Quarter both score 0: Year volume {pct(ratios['Year'], COND_RATIO)} of {of},"
                f" Quarter {pct(ratios['Quarter'], COND_RATIO)}, needs {pct(COND_RATIO)}")
    if verdict == "PASS":
        names = ", ".join(MATURITIES[:-1]) + f" and {MATURITIES[-1]}"
        return f"{names} volumes all at least {pct(PASS_RATIO)} of {of}"
    causes = []
    for m in MATURITIES:
        if scores[m] == "ND":
            causes.append(f"{m} ND: not measured")
        elif scores[m] != "2":
            cut, to = (PASS_RATIO, 2) if scores[m] == "1" else (COND_RATIO, 1)
            causes.append(f"{m} scores {scores[m]}: volume {pct(ratios[m], cut)} of {of},"
                          f" needs {pct(cut)} for {to}")
    return "; ".join(causes)


def scored_daily(eex: pd.DataFrame, eu: pd.DataFrame) -> pd.DataFrame:
    """Daily Base volume in MWh per area, exchange and scored maturity, all listed contracts."""
    both = pd.concat([eex, eu], ignore_index=True)
    both = both[(both["product"] == MAIN_PRODUCT) & both["maturity_type"].isin(MATURITIES)]
    return daily(in_unit(both, "mwh").assign(view="all_listed"))


def volume_source(area: str, ref_source: str, day: pd.DataFrame) -> str:
    """The exchange an area's volume is read from against a reference: the reference's own
    exchange when the area trades there, otherwise the exchange that lists it. Never both."""
    listed = set(day.loc[day["futures_area"] == area, "source"])
    return ref_source if ref_source in listed or not listed else min(listed)


def window_ratios(area: pd.DataFrame, ref: pd.DataFrame) -> dict[str, float]:
    """Per scored maturity: the area's total volume / the reference's, over the trade dates both
    have rows. A maturity the area does not list is 0; an area with no rows at all is ND (empty).
    Empty also where the reference traded nothing on those dates (the ratio is undefined)."""
    keys = ["maturity_type", "trade_date"]
    m = area.merge(ref[keys + ["volume"]], on=keys, suffixes=("", "_ref"), how="inner")
    s = m.groupby("maturity_type")[["volume", "volume_ref"]].sum()
    ratio = (s["volume"] / s["volume_ref"].where(s["volume_ref"] > 0)).round(4)
    listed = set(area["maturity_type"])
    return {m: ratio.get(m, float("nan")) if m in listed else 0.0 if listed else float("nan")
            for m in MATURITIES}


def verdict_table(day: pd.DataFrame) -> pd.DataFrame:
    """Gate 4 liquidity verdict per screen futures area, once against each SE3 reference.
    ``day`` holds daily volumes in MWh from ``scored_daily``."""
    rows = []
    for ref, (ref_source, ref_area) in VERDICT_REFERENCES.items():
        r = day[(day["futures_area"] == ref_area) & (day["source"] == ref_source)]
        for area in dict.fromkeys(FUTURES_AREA_OF.values()):
            src = volume_source(area, ref_source, day)
            ratios = window_ratios(day[(day["futures_area"] == area) & (day["source"] == src)], r)
            scores = {m: score_ratio(x) for m, x in ratios.items()}
            verdict = market_verdict(scores)
            rows.append({"futures_area": area, "reference": ref, "volume_source": src,
                         **{f"ratio_{m.lower()}": ratios[m] for m in MATURITIES},
                         **{f"score_{m.lower()}": scores[m] for m in MATURITIES},
                         "gate4_liquidity_verdict": verdict,
                         "reason": liquidity_reason(ratios, scores, verdict, ref)})
    return pd.DataFrame(rows)


def contract_dips(obs: pd.DataFrame) -> pd.Series:
    """Per area and source: trade dates listing fewer contracts than both neighbouring dates."""
    by = ["futures_area", "source"]
    n = obs.groupby(by + ["trade_date"]).size().rename("n").reset_index().sort_values(by + ["trade_date"])
    prev, nxt = n.groupby(by)["n"].shift(1), n.groupby(by)["n"].shift(-1)
    return n[(n["n"] < prev) & (n["n"] < nxt)].groupby(by)["trade_date"].apply(list)


def coverage_table(obs: pd.DataFrame, runs: pd.DataFrame, calendar: list[str]) -> pd.DataFrame:
    """One row per screen market and reference area; ``calendar`` holds the expected trade dates."""
    dips = contract_dips(obs)
    log_from = {s: g["started_at_utc"].min()[:10] for s, g in runs.groupby("source")}
    rows = []
    for zone, area in [*FUTURES_AREA_OF.items(), *((a, a) for a in REFERENCE_AREAS)]:
        sub = obs[obs["futures_area"] == area]
        sources = sorted(sub["source"].unique())
        main_src = "EEX" if "EEX" in sources else (sources[0] if sources else "")
        s = sub[sub["source"] == main_src]
        dates = sorted(s["trade_date"].unique())
        expected = [d for d in calendar if dates and dates[0] <= d <= dates[-1]]
        missing = sorted(set(expected) - set(dates))
        bad = [r for r in problem_runs(runs, dt.date.fromisoformat(dates[0]), dt.date.fromisoformat(dates[-1]))
               if r["source"] == main_src and not r["covered_by"]] if dates else []
        notes = []
        if area == "IT":
            notes.append("one EEX IT futures market shared by the seven Italian zones")
        if zone == "DE-LU":
            notes.append("DE futures = DE-LU zone (label mapping only)")
        if area in EURONEXT_ONLY_AREAS:
            notes.append("Euronext EPAD only; lots converted to MWh for the verdicts")
        if area in ("SE3", "NORDIC") and "EURONEXT" in sources:
            notes.append("also on Euronext (separate table and reference); never added to EEX")
        if area in REFERENCE_AREAS:
            notes.append(REFERENCE_AREAS[area])
        rows.append({
            "zone": zone, "futures_area": area,
            "role": "reference" if area in REFERENCE_AREAS else "screen",
            "source": main_src, "other_sources": ";".join(x for x in sources if x != main_src),
            "has_futures_in_source": bool(len(s)),
            "products_listed": ";".join(sorted(s["product"].unique())),
            "maturities_listed": ";".join(m for m in ALL_MATURITIES if m in set(s["maturity_type"])),
            "first_trade_date": dates[0] if dates else "", "last_trade_date": dates[-1] if dates else "",
            "trade_dates": len(dates), "missing_dates": len(missing),
            "missing_date_list": ";".join(missing),
            "contract_dip_dates": ";".join(dips.get((area, main_src), [])),
            "run_log_from": log_from.get(main_src, ""),
            "uncovered_problem_runs": ";".join(f"{r['started']} {r['status']}" for r in bad),
            "notes": "; ".join(notes),
        })
    return pd.DataFrame(rows)


def build(archive: Path, euronext_dir: Path | None = None) -> dict:
    """All tables. Euronext readings come from the archive plus, when given, the raw snapshots."""
    obs, runs = read_archive(archive)
    eex = obs[obs["source"] == "EEX"]
    data_date = eex["trade_date"].max()
    eu = obs[obs["source"] == "EURONEXT"]
    eu_loaded = eu["trade_date"].max() if len(eu) else "none"
    if euronext_dir:
        eu = pd.concat([eu, read_euronext_csvs(euronext_dir)], ignore_index=True)
    eu = euronext_mwh(euronext_final(eu, data_date))
    main, peak = liquidity_tables(eex)
    day = scored_daily(eex, eu)
    coverage = coverage_table(pd.concat([eex, eu], ignore_index=True), runs,
                              sorted(eex["trade_date"].unique()))
    return {"main": main, "peak": peak, "lots": lots_table(eu), "coverage": coverage,
            "verdicts": verdict_table(day), "common_dates": common_dates_table(day, lots_traded(eex, eu)),
            "data_date": data_date, "eu_loaded": eu_loaded}


def _md(frame: pd.DataFrame) -> str:
    """A Markdown table with its columns padded to line up."""
    rows = [list(map(str, r)) for r in [frame.columns, *frame.itertuples(index=False)]]
    width = [max(len(r[i]) for r in rows) for i in range(frame.shape[1])]
    line = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, width)) + " |"
    return "\n".join([line(rows[0]), line(["-" * w for w in width]), *map(line, rows[1:])])


def _num(v: float) -> str:
    return "" if pd.isna(v) else f"{v:,.0f}" if abs(v) >= 10 else f"{v:.3g}"


def _pct(v: float) -> str:
    return "" if pd.isna(v) else f"{v:.0%}"


def _shares(window: pd.DataFrame, area: str) -> str:
    """Share of trade dates with volume, Month / Quarter / Year, from a table's window rows."""
    s = window[window["futures_area"] == area].set_index("maturity_type")["share_days_traded"]
    return " / ".join(_pct(s.get(m)) or "–" for m in MATURITIES)


def headline(table: pd.DataFrame, areas, maturities, cells: dict) -> pd.DataFrame:
    """Whole window, all listed: one row per area, maturity types side by side in each cell."""
    w = table[(table["period"] == WINDOW) & (table["view"] == "all_listed")]
    w = w.set_index(["futures_area", "maturity_type"])
    rows = []
    for a in (x for x in areas if x in w.index.get_level_values(0)):
        r = {"area": a + (" (reference)" if a in REFERENCE_AREAS else "")}
        for label, (col, f) in cells.items():
            r[label] = " / ".join(f(w.loc[(a, m), col]) if (a, m) in w.index else "–" for m in maturities)
        rows.append(r)
    return pd.DataFrame(rows)


def render_report(res: dict, names: dict[str, str], archive_name: str) -> str:
    """Fill the Markdown template with this run's numbers."""
    main, lots, cov = res["main"], res["lots"], res["coverage"]
    w = main[main["period"] == WINDOW]
    lw = lots[lots["period"] == WINDOW]
    listed = lambda s: ", ".join(s) or "none"
    gaps = cov[cov["missing_dates"] > 0]
    problems = cov[cov["uncovered_problem_runs"].fillna("") != ""]
    main_cells = {"days traded": ("share_days_traded", _pct), "avg MWh/day": ("avg_daily_mwh_all_days", _num),
                  "÷ SE3 zonal": ("ratio_to_se3_zonal", _num), "÷ Nordic": ("ratio_to_nordic_system", _num)}
    lots_cells = {"days traded": ("share_days_traded", _pct), "avg lots/day": ("avg_daily_lots_all_days", _num),
                  "avg open interest (lots)": ("avg_open_interest_lots", _num)}
    return Template(REPORT_TEMPLATE.read_text(encoding="utf-8")).substitute(
        built=f"{dt.datetime.now(dt.UTC):%Y-%m-%d %H:%M}", archive=archive_name, schema=SCHEMA_VERSION,
        first=w["period_first_date"].min(), last=w["period_last_date"].max(),
        n_days=int(w["trade_dates"].max()),
        main_file=names["main"], peak_file=names["peak"], lots_file=names["lots"],
        coverage_file=names["coverage"], verdict_file=names["verdicts"], lot_mw=LOT_MW,
        gate4_reference=GATE4_REFERENCE, gate4_reference_label=REFERENCE_LABELS[GATE4_REFERENCE],
        common_file=names["common_dates"],
        verdicts=_md(res["verdicts"].round(3).fillna("")),
        headline=_md(headline(main, HEADLINE_ORDER, MATURITIES, main_cells)),
        lots_headline=_md(headline(lots, EURONEXT_AREAS, EURONEXT_MATURITIES, lots_cells)),
        eu_first=lw["period_first_date"].min(), eu_last=lw["period_last_date"].max(),
        eu_days=int(lw["trade_dates"].max()) if len(lw) else 0, eu_loaded=res["eu_loaded"],
        se3_eex_share=_shares(w[w["view"] == "all_listed"], "SE3"), se3_eu_share=_shares(lw, "SE3"),
        mapping=_md(cov.groupby("futures_area", sort=False)["zone"].apply(", ".join).reset_index()),
        run_log=cov.loc[cov["source"] == "EEX", "run_log_from"].min(),
        euronext=listed(cov.loc[cov["source"] == "EURONEXT", "zone"]),
        no_futures=listed(cov.loc[~cov["has_futures_in_source"], "zone"]),
        gaps=listed(f"{z} ({n}: {d.replace(';', ', ')})"
                    for z, n, d in zip(gaps["zone"], gaps["missing_dates"], gaps["missing_date_list"])),
        problems=listed(f"{z}: {p}" for z, p in zip(problems["zone"], problems["uncovered_problem_runs"])),
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--euronext-dir", type=Path, help="the collector's data/raw folder")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    eu_dir = args.euronext_dir.expanduser() if args.euronext_dir else None
    res = build(args.archive.expanduser(), eu_dir)
    d = res["data_date"]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    names = {}
    for name, stem in (("main", f"futures_liquidity_{d}"), ("peak", f"futures_liquidity_peak_{d}"),
                       ("lots", f"futures_liquidity_euronext_lots_{d}"),
                       ("coverage", f"futures_liquidity_coverage_{d}"),
                       ("verdicts", f"futures_liquidity_verdicts_{d}"),
                       ("common_dates", f"futures_liquidity_common_dates_{d}")):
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
