"""One per-contract futures dataset from EEX and Euronext, volume in MWh (Beta, exploratory).

    python -m metrics.futures_combined --archive data/raw/power_futures/power_futures.sqlite \
        --euronext-dir data/raw/power_futures/euronext-collector/data/raw

Writes ``data/processed/futures/futures_combined_obs_<date>.csv`` (one row per venue x contract x
trade date) and ``futures_combined_coverage_<date>.csv`` (which trade dates each venue covers).

What is merged, base load, Month / Quarter / Year:

* EEX zonal and system futures for the screen areas, volume as reported in MWh.
* Euronext Nordic System Price futures -> area NORDIC, and Euronext EPAD futures for SE3 and LT.
  Euronext reports volume in lots; 1 lot = 1 MW over every hour of the delivery period
  (Euronext contract specifications), so MWh = lots x delivery hours.

Why adding the venues does not double count: each trade is executed on, or registered at, one
venue and cleared by that venue's clearing house (EEX -> European Commodity Clearing, Euronext ->
Euronext Clearing), and each venue reports only its own trades. One rule keeps a hedge from being
counted twice inside Euronext: an SE3 price hedge there is a system future plus an SE3 EPAD, so
the SE3 area counts the EPAD only and the system future counts only under NORDIC.

Euronext publishes a snapshot, not a history: a day the collector missed is lost. Only the
session's final reading per contract and day is kept (``futures_liquidity.euronext_final``), and
``in_common_window`` marks the trade dates both venues cover, which every combined metric uses.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

from metrics.futures_liquidity import euronext_final, read_euronext_csvs

SCHEMA_VERSION = "futures-combined-0.1"
REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = REPO / "data" / "processed" / "futures"
PRODUCTS = ("Month", "Quarter", "Year")
EEX_AREAS = ("DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL")
EURONEXT_AREAS = ("NORDIC", "SE3", "LT")          # system price, SE3 EPAD, LT EPAD
DELIVERY_TZ = "Europe/Stockholm"                  # Nordic delivery hours (same offset as CET)

COLUMNS = ["venue", "contract_kind", "trade_date", "futures_area", "maturity_type", "delivery_label",
           "delivery_start", "delivery_end", "delivery_hours", "volume_lots", "volume_mwh",
           "volume_mwh_basis", "settlement_price", "in_common_window", "schema_version"]
COVERAGE_COLUMNS = ["trade_date", "eex", "euronext", "in_common_window"]


def _query(archive: Path, sql: str, params: list) -> pd.DataFrame:
    conn = sqlite3.connect(f"file:{Path(archive).as_posix()}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def read_eex(archive: Path) -> pd.DataFrame:
    return _query(archive, f"""
        SELECT trade_date, bidding_zone AS futures_area, zone_kind, maturity_type, delivery_label,
               delivery_start, delivery_end, volume_mwh, volume_lots, settlement_price
        FROM observations
        WHERE source = 'EEX' AND product = 'Base'
          AND maturity_type IN ({",".join("?" * len(PRODUCTS))})
          AND bidding_zone IN ({",".join("?" * len(EEX_AREAS))})
    """, [*PRODUCTS, *EEX_AREAS])


def read_euronext(archive: Path, euronext_dir: Path | None) -> pd.DataFrame:
    """Archive rows plus raw snapshots, all columns needed here."""
    eu = _query(archive, "SELECT * FROM observations WHERE source = 'EURONEXT'", [])
    frames = [eu]
    if euronext_dir:
        files = sorted(Path(euronext_dir).glob("*/*_euronext.csv"))
        frames += [pd.read_csv(f, dtype={"source_timestamp": str}) for f in files]
    out = pd.concat(frames, ignore_index=True).rename(columns={"bidding_zone": "futures_area"})
    return out[out["product"] == "Base"]


def delivery_hours(start: pd.Series, end: pd.Series) -> pd.Series:
    """Hours from the start of the first delivery day to the end of the last (DST-correct)."""
    s = pd.to_datetime(start).dt.tz_localize(DELIVERY_TZ)
    e = (pd.to_datetime(end) + pd.Timedelta(days=1)).dt.tz_localize(DELIVERY_TZ)
    return ((e - s).dt.total_seconds() / 3600).round().astype("Int64")


def eex_part(eex: pd.DataFrame) -> pd.DataFrame:
    return eex.assign(venue="EEX", contract_kind=eex["zone_kind"].map({"system": "system"}).fillna("zonal"),
                      delivery_hours=delivery_hours(eex["delivery_start"], eex["delivery_end"]),
                      volume_mwh=eex["volume_mwh"].fillna(0.0), volume_mwh_basis="reported")


def euronext_part(eu: pd.DataFrame, last_date: str) -> pd.DataFrame:
    f = euronext_final(eu, last_date)
    f = f[f["futures_area"].isin(EURONEXT_AREAS) & f["maturity_type"].isin(PRODUCTS)].copy()
    f["delivery_hours"] = delivery_hours(f["delivery_start"], f["delivery_end"])
    f["volume_lots"] = f["volume_lots"].fillna(0.0)
    f["volume_mwh"] = f["volume_lots"] * f["delivery_hours"].astype(float)
    return f.assign(venue="EURONEXT", contract_kind=f["zone_kind"], volume_mwh_basis="lots x delivery hours")


def build(eex: pd.DataFrame, eu: pd.DataFrame) -> dict:
    eex_dates = sorted(eex["trade_date"].unique())
    a = eex_part(eex)
    b = euronext_part(eu, eex_dates[-1])
    eu_dates = sorted(b["trade_date"].unique())
    cov = pd.DataFrame({"trade_date": sorted(set(eex_dates) | set(eu_dates))})
    cov["eex"] = cov["trade_date"].isin(eex_dates)
    cov["euronext"] = cov["trade_date"].isin(eu_dates)
    cov["in_common_window"] = cov["eex"] & cov["euronext"]
    common = set(cov.loc[cov["in_common_window"], "trade_date"])
    obs = pd.concat([a, b], ignore_index=True)
    obs["in_common_window"] = obs["trade_date"].isin(common)
    obs["schema_version"] = SCHEMA_VERSION
    obs = obs.sort_values(["venue", "futures_area", "maturity_type", "delivery_start", "trade_date"])
    return {"obs": obs[COLUMNS].reset_index(drop=True), "coverage": cov[COVERAGE_COLUMNS],
            "data_date": eex_dates[-1]}


def latest(out_dir: Path = DEFAULT_OUT_DIR, kind: str = "obs") -> Path:
    files = sorted(Path(out_dir).glob(f"futures_combined_{kind}_*.csv"))
    if not files:
        raise FileNotFoundError(f"no futures_combined_{kind}_<date>.csv in {out_dir}; "
                                "run python -m metrics.futures_combined first")
    return files[-1]


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--euronext-dir", type=Path, help="the collector's data/raw folder")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    archive = args.archive.expanduser()
    res = build(read_eex(archive), read_euronext(archive, args.euronext_dir))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for key in ("obs", "coverage"):
        path = args.out_dir / f"futures_combined_{key}_{res['data_date']}.csv"
        res[key].to_csv(path, index=False)
        print(f"wrote {path} ({len(res[key])} rows)")
    return res


if __name__ == "__main__":
    main()
