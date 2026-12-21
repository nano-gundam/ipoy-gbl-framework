"""Futures churn ratio per futures area (Beta, exploratory; no gate uses it yet).

    python -m metrics.futures_churn

Churn = base-load futures volume traded in the window (MWh) / electricity consumed in the
same zone(s) over the same calendar days (MWh). It takes the market's size out of the
volume, so a small market and a large one can be compared on how actively each hedges.

Inputs:
* volume: the newest merged EEX + Euronext dataset (metrics.futures_combined), base load, trade
  dates both venues cover only, in two venue views (``EEX`` and ``EEX+Euronext``).
* consumption: ENTSO-E actual total load. Screen zones from the harmonised hourly files
  (``data/processed/entsoe/hourly``); the Nordic system zones, which are not screen zones,
  from the raw total-load files (``data/raw/entsoe/total_load``), resampled to hourly means.

Consumption = mean hourly load over the covered hours x hours from the first to the last common
trade date, so a few missing hours do not bias it down (missing hours are counted in the output).
Some EEX trade dates in that span have no Euronext reading; their volume is left out of both
views, so consumption is scaled by the same share: common trade dates / EEX trade dates in the span.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from metrics import futures_combined

SCHEMA_VERSION = "futures-churn-0.2"
REPO = Path(__file__).resolve().parents[1]
INDICATORS = REPO / "data" / "processed" / "indicators"
HOURLY = REPO / "data" / "processed" / "entsoe" / "hourly"
RAW_LOAD = REPO / "data" / "raw" / "entsoe" / "total_load"
MARKET_TZ = "Europe/Brussels"
PRODUCTS = ("Month", "Quarter", "Year")
ALL = "All"

# futures area -> (load source, zones). The Italian future settles on the national price (PUN),
# so it is set against all seven Italian zones; the Nordic system price against all Nordic zones.
LOAD_ZONES: dict[str, tuple[str, tuple[str, ...]]] = {
    "DE": ("hourly", ("DE-LU",)),
    "IT": ("hourly", ("IT-NORD", "IT-CNOR", "IT-CSUD", "IT-SUD", "IT-CALA", "IT-SICI", "IT-SARD")),
    "ES": ("hourly", ("ES",)),
    "NL": ("hourly", ("NL",)),
    "PL": ("hourly", ("PL",)),
    "SE3": ("hourly", ("SE3",)),
    "LT": ("hourly", ("LT",)),
    "NORDIC": ("raw", ("SE_1", "SE_2", "SE_3", "SE_4", "NO_1", "NO_2", "NO_3", "NO_4", "NO_5",
                       "FI", "DK_1", "DK_2")),
}
VIEWS = {"EEX": ("EEX",), "EEX+Euronext": ("EEX", "EURONEXT")}
COLUMNS = ["venues", "futures_area", "maturity_type", "window_first_date", "window_last_date",
           "common_trade_dates", "eex_trade_dates_in_span", "volume_mwh", "euronext_share_of_volume",
           "load_mwh_span", "load_mwh", "load_hours", "load_hours_missing", "load_zones", "churn",
           "share_of_area_volume", "churn_ratio_to_se3_zonal", "churn_ratio_to_nordic_system",
           "schema_version"]


def _zone_load(kind: str, zone: str, years: list[int]) -> pd.Series:
    if kind == "hourly":
        return pd.read_parquet(HOURLY / f"{zone}.parquet")["load_mw"]
    frames = [pd.read_parquet(p)["Actual Load"] for y in years
              if (p := RAW_LOAD / zone / f"{y}.parquet").exists()]
    if not frames:
        raise FileNotFoundError(f"no raw total load for {zone} in {years}")
    return pd.concat(frames)


def window_energy(load_mw: pd.Series, first: str, last: str) -> tuple[float, int, int]:
    """(MWh, hours in window, missing hours) over calendar days first..last in market time."""
    start = pd.Timestamp(first, tz=MARKET_TZ)
    end = pd.Timestamp(last, tz=MARKET_TZ) + pd.Timedelta(days=1)
    s = load_mw.tz_convert(MARKET_TZ)
    hourly = s[(s.index >= start) & (s.index < end)].resample("h").mean()
    hours = int((end - start) / pd.Timedelta(hours=1))             # DST-correct count
    hourly = hourly.reindex(pd.date_range(start, end, freq="h", inclusive="left"))
    missing = int(hourly.isna().sum())
    if missing == hours:
        raise ValueError("no load data in the window")
    return float(hourly.mean() * hours), hours, missing


def area_load(area: str, first: str, last: str, loader=_zone_load) -> dict:
    kind, zones = LOAD_ZONES[area]
    years = sorted({pd.Timestamp(first).year, pd.Timestamp(last).year})
    mwh = hours = missing = 0
    for z in zones:
        e, h, m = window_energy(loader(kind, z, years), first, last)
        mwh, hours, missing = mwh + e, h, missing + m
    return {"load_mwh": mwh, "load_hours": hours, "load_hours_missing": missing,
            "load_zones": " ".join(zones)}


def build(obs: pd.DataFrame, coverage: pd.DataFrame, loader=_zone_load) -> pd.DataFrame:
    common = sorted(coverage.loc[coverage["in_common_window"].astype(bool), "trade_date"])
    first, last = common[0], common[-1]
    span = coverage[(coverage["trade_date"] >= first) & (coverage["trade_date"] <= last)]
    n_span = int(span["eex"].astype(bool).sum())
    factor = len(common) / n_span
    o = obs[obs["in_common_window"].astype(bool) & obs["maturity_type"].isin(PRODUCTS)
            & obs["futures_area"].isin(list(LOAD_ZONES))]
    loads = {a: area_load(a, first, last, loader) for a in LOAD_ZONES if a in set(o["futures_area"])}
    rows = []
    for view, venues in VIEWS.items():
        v = o[o["venue"].isin(venues)]
        for area, g in v.groupby("futures_area"):
            vols = g.groupby("maturity_type")["volume_mwh"].sum().to_dict()
            eu = g[g["venue"] == "EURONEXT"].groupby("maturity_type")["volume_mwh"].sum().to_dict()
            vols[ALL], eu[ALL] = sum(vols.values()), sum(eu.values())
            for product, vol in vols.items():
                rows.append({"venues": view, "futures_area": area, "maturity_type": product,
                             "window_first_date": first, "window_last_date": last,
                             "common_trade_dates": len(common), "eex_trade_dates_in_span": n_span,
                             "volume_mwh": vol,
                             "euronext_share_of_volume": eu.get(product, 0.0) / vol if vol > 0 else float("nan"),
                             **loads[area], "load_mwh_span": loads[area]["load_mwh"],
                             "load_mwh": loads[area]["load_mwh"] * factor})
    out = pd.DataFrame(rows)
    out["churn"] = out["volume_mwh"] / out["load_mwh"]
    key = ["venues", "futures_area"]
    total = out[out["maturity_type"] == ALL].set_index(key)["volume_mwh"]
    out["share_of_area_volume"] = out["volume_mwh"] / out.set_index(key).index.map(total).to_numpy()
    for col, ref in (("churn_ratio_to_se3_zonal", "SE3"), ("churn_ratio_to_nordic_system", "NORDIC")):
        ref_churn = out[out["futures_area"] == ref].set_index(["venues", "maturity_type"])["churn"]
        out[col] = out["churn"] / out.set_index(["venues", "maturity_type"]).index.map(ref_churn).to_numpy()
    out["schema_version"] = SCHEMA_VERSION
    rank = {p: i for i, p in enumerate((*VIEWS, *PRODUCTS, ALL))}
    out = out.sort_values(["venues", "futures_area", "maturity_type"],
                          key=lambda s: s.map(rank) if s.name != "futures_area" else s).reset_index(drop=True)
    return out[COLUMNS]


def main(argv: list[str] | None = None) -> Path:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=INDICATORS)
    args = ap.parse_args(argv)
    src, cov = futures_combined.latest(kind="obs"), futures_combined.latest(kind="coverage")
    out = build(pd.read_csv(src), pd.read_csv(cov))
    stamp = src.stem.rsplit("_", 1)[-1]
    path = args.out_dir / f"futures_churn_{stamp}.csv"
    out.to_csv(path, index=False)
    print(f"{src.name} -> {path.name}: {len(out)} rows")
    return path


if __name__ == "__main__":
    main()
