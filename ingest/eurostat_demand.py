"""Download final electricity consumption by sector from Eurostat (nrg_bal_c).

Market-size context for Gate 3 (G3-01): who uses the electricity in each country.
Business demand = industry + commercial and public services, the same formula as
docs/sources/gate3-base-data.md (Eurostat FC_IND_E + FC_OTH_CP_E, SIEC E7000).
This script adds total final consumption (FC_E), so the industry share can be computed.

Geography is national: SE is all of Sweden (not SE3), DE is Germany without
Luxembourg, IT is all of Italy. Eurostat revises past years, so a new run can
differ slightly from the figures in gate3-base-data.md.

Output (one row per country and year):

    data/processed/indicators/eurostat_electricity_demand_<run date>.csv
        geo, year, industry_twh, commercial_twh, households_twh, transport_twh,
        final_total_twh, business_twh, industry_share_pct, business_share_pct

Usage:
    python ingest/eurostat_demand.py                    # the seven screen countries, 2015 onwards
    python ingest/eurostat_demand.py --geos SE FI DK    # a subset
"""

import argparse
from datetime import date
from pathlib import Path

import pandas as pd
import requests

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_bal_c"
OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "indicators"
GEOS = ["SE", "NL", "DE", "ES", "PL", "LT", "IT"]
BALANCES = {
    "FC_IND_E": "industry_twh",
    "FC_OTH_CP_E": "commercial_twh",
    "FC_OTH_HH_E": "households_twh",
    "FC_TRA_E": "transport_twh",
    "FC_E": "final_total_twh",
}


def fetch(geos: list[str], since: int) -> pd.DataFrame:
    params = [("format", "JSON"), ("lang", "EN"), ("unit", "GWH"), ("siec", "E7000"),
              ("sinceTimePeriod", str(since))]
    params += [("nrg_bal", b) for b in BALANCES] + [("geo", g) for g in geos]
    r = requests.get(API, params=params, timeout=60)
    r.raise_for_status()
    js = r.json()

    # JSON-stat: values are keyed by a flat index over all dimensions in js["id"] order.
    dims, sizes = js["id"], js["size"]
    labels = {d: {i: k for k, i in js["dimension"][d]["category"]["index"].items()} for d in dims}
    rows = []
    for flat, value in js["value"].items():
        pos, rest = {}, int(flat)
        for d, s in zip(reversed(dims), reversed(sizes)):
            pos[d] = labels[d][rest % s]
            rest //= s
        rows.append({"geo": pos["geo"], "year": int(pos["time"]), "nrg_bal": pos["nrg_bal"], "gwh": value})
    return pd.DataFrame(rows)


def build(raw: pd.DataFrame) -> pd.DataFrame:
    wide = raw.pivot_table(index=["geo", "year"], columns="nrg_bal", values="gwh").rename(columns=BALANCES) / 1000
    wide = wide.dropna(subset=["industry_twh", "commercial_twh", "final_total_twh"])
    wide["business_twh"] = wide["industry_twh"] + wide["commercial_twh"]
    wide["industry_share_pct"] = wide["industry_twh"] / wide["final_total_twh"] * 100
    wide["business_share_pct"] = wide["business_twh"] / wide["final_total_twh"] * 100
    cols = list(BALANCES.values()) + ["business_twh", "industry_share_pct", "business_share_pct"]
    return wide[cols].round(2).reset_index()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--geos", nargs="+", default=GEOS)
    ap.add_argument("--since", type=int, default=2015)
    args = ap.parse_args()
    out = build(fetch(args.geos, args.since))
    path = OUT_DIR / f"eurostat_electricity_demand_{date.today():%Y-%m-%d}.csv"
    out.to_csv(path, index=False)
    print(f"Wrote {path} ({len(out)} rows, years {out['year'].min()}–{out['year'].max()})")
    latest = out[out["year"] == out["year"].max()]
    print(latest[["geo", "business_twh", "final_total_twh", "industry_share_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
