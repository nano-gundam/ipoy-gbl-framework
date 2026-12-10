"""Futures term structure and robustness per futures area (Beta, exploratory; no gate uses them).

    python -m metrics.futures_depth            # reads the newest futures_combined_obs_<date>.csv

Input: the merged EEX + Euronext dataset (metrics.futures_combined), base load, Month / Quarter /
Year, trade dates both venues cover only. Every table comes in two venue views, ``EEX`` and
``EEX+Euronext``, on the same trade dates so they compare like for like.

* ``futures_term_structure_<date>.csv``: traded MWh by lead time, the time from the trade date
  to the start of the delivery period. Buckets: under 3 months, 3 to 12 months, over 12 months.
  Lead time is to the *start* of delivery, so a Cal-27 trade on 8 Dec 2026 counts as under
  3 months even though delivery runs a full year.
* ``futures_robustness_<date>.csv``: share of trade dates with any volume, median daily volume,
  the share of volume on the five busiest days (perfectly even trading puts 5/N there), and the
  share of settlement prices published on days the contract did not trade.

No volume reported (EEX: null; Euronext: no lots) counts as zero traded volume.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from metrics import futures_combined

SCHEMA_VERSION = "futures-depth-0.2"
DEFAULT_OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "indicators"
AREAS = ("DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL", "LT")
PRODUCTS = ("Month", "Quarter", "Year")
ALL = "All"
VIEWS = {"EEX": ("EEX",), "EEX+Euronext": ("EEX", "EURONEXT")}
DAYS_PER_MONTH = 365.25 / 12
# (label, lower bound in months inclusive, upper bound exclusive)
BUCKETS = (("<3M", 0.0, 3.0), ("3-12M", 3.0, 12.0), (">12M", 12.0, float("inf")))
TOP_N_DAYS = 5

TERM_COLUMNS = ["venues", "futures_area", "maturity_type", "lead_bucket", "window_first_date",
                "window_last_date", "volume_mwh", "share_of_volume", "contracts_traded",
                "max_lead_months_traded", "schema_version"]
ROBUST_COLUMNS = ["venues", "futures_area", "maturity_type", "window_first_date", "window_last_date",
                  "trade_dates", "days_traded", "share_days_traded", "total_mwh", "mean_daily_mwh",
                  "median_daily_mwh", "top5_days_mwh", "top5_day_share", "even_top5_share", "max_day_share",
                  "contract_days", "settlements", "settlements_untraded", "share_settlements_untraded",
                  "euronext_share_of_volume", "schema_version"]


def lead_bucket(months: pd.Series) -> pd.Series:
    out = pd.Series(pd.NA, index=months.index, dtype="object")
    for label, lo, hi in BUCKETS:
        out[(months >= lo) & (months < hi)] = label
    out[months < 0] = BUCKETS[0][0]          # trading during delivery (not expected)
    return out


def prepare(obs: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Common-window rows for AREAS, with lead time; and the common trade dates."""
    o = obs[obs["in_common_window"].astype(bool) & obs["futures_area"].isin(AREAS)
            & obs["maturity_type"].isin(PRODUCTS)].copy()
    dates = sorted(obs.loc[obs["in_common_window"].astype(bool), "trade_date"].unique())
    o["volume"] = o["volume_mwh"].fillna(0.0)
    lead_days = (pd.to_datetime(o["delivery_start"]) - pd.to_datetime(o["trade_date"])).dt.days
    o["lead_months"] = lead_days / DAYS_PER_MONTH
    o["lead_bucket"] = lead_bucket(o["lead_months"])
    # one contract = venue + label: the same delivery on two venues is two contracts
    o["contract"] = o["venue"] + ":" + o["delivery_label"]
    return o, dates


def term_structure(o: pd.DataFrame, dates: list[str]) -> pd.DataFrame:
    both = pd.concat([o, o.assign(maturity_type=ALL)], ignore_index=True)
    traded = both[both["volume"] > 0]
    keys = ["futures_area", "maturity_type", "lead_bucket"]
    t = traded.groupby(keys).agg(volume_mwh=("volume", "sum"),
                                 contracts_traded=("contract", "nunique")).reset_index()
    areas = [a for a in AREAS if a in set(o["futures_area"])]
    full = pd.MultiIndex.from_product([areas, (*PRODUCTS, ALL), [b[0] for b in BUCKETS]], names=keys)
    t = t.set_index(keys).reindex(full).reset_index()
    t[["volume_mwh", "contracts_traded"]] = t[["volume_mwh", "contracts_traded"]].fillna(0)
    total = t.groupby(["futures_area", "maturity_type"])["volume_mwh"].transform("sum")
    t["share_of_volume"] = t["volume_mwh"] / total.where(total > 0)
    horizon = traded.groupby(["futures_area", "maturity_type"])["lead_months"].max()
    t["max_lead_months_traded"] = t.set_index(["futures_area", "maturity_type"]).index.map(horizon).to_numpy()
    t["window_first_date"], t["window_last_date"] = dates[0], dates[-1]
    return t


def robustness(o: pd.DataFrame, dates: list[str]) -> pd.DataFrame:
    rows = []
    for (area, product), g in o.groupby(["futures_area", "maturity_type"]):
        daily = g.groupby("trade_date")["volume"].sum().reindex(dates, fill_value=0.0)
        total = daily.sum()
        top = daily.nlargest(TOP_N_DAYS).sum()
        settled = g["settlement_price"].notna()
        rows.append({
            "futures_area": area, "maturity_type": product,
            "window_first_date": dates[0], "window_last_date": dates[-1],
            "trade_dates": len(dates), "days_traded": int((daily > 0).sum()),
            "total_mwh": total, "mean_daily_mwh": daily.mean(), "median_daily_mwh": daily.median(),
            "top5_days_mwh": top, "top5_day_share": top / total if total > 0 else float("nan"),
            "even_top5_share": TOP_N_DAYS / len(dates),
            "max_day_share": daily.max() / total if total > 0 else float("nan"),
            "contract_days": len(g), "settlements": int(settled.sum()),
            "settlements_untraded": int((settled & (g["volume"] <= 0)).sum()),
            "euronext_share_of_volume": (g.loc[g["venue"] == "EURONEXT", "volume"].sum() / total
                                         if total > 0 else float("nan")),
        })
    r = pd.DataFrame(rows)
    r["share_days_traded"] = r["days_traded"] / r["trade_dates"]
    r["share_settlements_untraded"] = r["settlements_untraded"] / r["settlements"].where(r["settlements"] > 0)
    return r


def _order(t: pd.DataFrame) -> pd.DataFrame:
    rank = {v: i for i, v in enumerate((*VIEWS, *AREAS, *PRODUCTS, ALL, *(b[0] for b in BUCKETS)))}
    keys = [c for c in ("venues", "futures_area", "maturity_type", "lead_bucket") if c in t]
    return t.sort_values(keys, key=lambda s: s.map(rank)).reset_index(drop=True)


def build(obs: pd.DataFrame) -> dict:
    o, dates = prepare(obs)
    terms, robs = [], []
    for view, venues in VIEWS.items():
        v = o[o["venue"].isin(venues)]
        terms.append(term_structure(v, dates).assign(venues=view))
        robs.append(robustness(v, dates).assign(venues=view))
    term = _order(pd.concat(terms, ignore_index=True).assign(schema_version=SCHEMA_VERSION))
    robust = _order(pd.concat(robs, ignore_index=True).assign(schema_version=SCHEMA_VERSION))
    return {"term": term[TERM_COLUMNS], "robust": robust[ROBUST_COLUMNS], "data_date": dates[-1]}


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--combined", type=Path, help="futures_combined_obs_<date>.csv (default: newest)")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    src = args.combined or futures_combined.latest()
    res = build(pd.read_csv(src))
    stamp = src.stem.rsplit("_", 1)[-1]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for key, stem in (("term", "futures_term_structure"), ("robust", "futures_robustness")):
        path = args.out_dir / f"{stem}_{stamp}.csv"
        res[key].to_csv(path, index=False)
        print(f"wrote {path} ({len(res[key])} rows)")
    return res


if __name__ == "__main__":
    main()
