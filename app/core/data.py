"""Data loading for the GBL screen app.

Every number comes from files the metrics scripts already wrote; the app computes no
indicator, score or verdict. It only filters, aggregates for display (means over the recent
window) and ranks. The newest file of each kind is picked by the date in its name, and a file
is reread when it changes on disk, so a new run of the metrics scripts shows up without code
changes. Rule values (benchmark, crisis year, recent window, Gate 4 reference and ratios) are read from
``config/thresholds_pw04.csv``, the same table the metrics scripts use.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import streamlit as st

REPO = Path(__file__).resolve().parents[2]
INDICATORS = REPO / "data" / "processed" / "indicators"
THRESHOLDS = REPO / "config" / "thresholds_pw04.csv"
KYOS_DIR = REPO / "data" / "raw" / "kyos"
CHECKS_CSV = REPO / "docs" / "sources" / "pw04_mr_01_tests_v1_9.csv"
SCORECARDS_MD = REPO / "docs" / "sources" / "pw04_mr_01_seven_market_consolidated_scorecards_v1_5.md"


@st.cache_data
def _read(path: Path, mtime: float) -> pd.DataFrame:      # mtime: reread when the file changes
    return pd.read_csv(path, keep_default_na=False, na_values=[""])


def read_file(path: Path) -> pd.DataFrame:
    return _read(path, path.stat().st_mtime)


# ---------------------------------------------------------------- rule values
def thresholds() -> pd.DataFrame:
    return read_file(THRESHOLDS)


def _rule(gate: str, setting: str) -> str:
    t = thresholds()
    return str(t[(t["gate"] == gate) & (t["setting"] == setting)]["value"].iloc[0])


BENCHMARK = _rule("gate2", "benchmark")
GATE4_REFERENCE = _rule("gate4", "se3_reference")      # the SE3 futures the Gate 4 verdict is read against
FUTURES_REFERENCES = {"SE3": "EEX SE3 zonal", "NORDIC": "EEX Nordic system",
                      "EURONEXT_SE3": "Euronext SE3 EPAD", "EURONEXT_NORDIC": "Euronext Nordic system"}
GATE4_REFERENCE_LABEL = FUTURES_REFERENCES[GATE4_REFERENCE]
CRISIS_YEAR = int(_rule("gate2", "crisis_year"))
RECENT_MONTHS = int(_rule("gate2", "recent_months"))
# Crisis switch (rules-pw04 §2): the back-test drops the crisis contract year and the next one,
# struck on crisis prices. Applied in metrics/gate4_backtest.py; repeated here for labels only.
CRISIS_CONTRACT_YEARS = [CRISIS_YEAR, CRISIS_YEAR + 1]

# Zone metadata. Coordinates are approximate zone centres, for map markers only.
# whole_country: the bidding zone covers the whole country (shaded on the map); SE3 and the
# Italian zones are parts of a country and are shown as points only.
ZONES: dict[str, dict] = {
    "SE3": {"country": "SE3", "name": "SE3 bidding zone (Sweden)", "iso3": "SWE", "whole_country": False,
            "lat": 59.4, "lon": 15.2, "futures": "SE3", "kyos": "SE/SE3"},
    "NL": {"country": "NL", "name": "Netherlands", "iso3": "NLD", "whole_country": True,
           "lat": 52.2, "lon": 5.6, "futures": "NL", "kyos": "NL/NL"},
    "DE-LU": {"country": "DE-LU", "name": "Germany–Luxembourg", "iso3": "DEU", "whole_country": True,
              "lat": 51.0, "lon": 10.4, "futures": "DE", "kyos": "DE/DE"},
    "ES": {"country": "ES", "name": "Spain", "iso3": "ESP", "whole_country": True,
           "lat": 40.2, "lon": -3.7, "futures": "ES", "kyos": "ES/ES"},
    "PL": {"country": "PL", "name": "Poland", "iso3": "POL", "whole_country": True,
           "lat": 52.1, "lon": 19.4, "futures": "PL", "kyos": "PL/PL"},
    "LT": {"country": "LT", "name": "Lithuania", "iso3": "LTU", "whole_country": True,
           "lat": 55.3, "lon": 23.9, "futures": "LT", "kyos": "LT/LT"},
    "IT-NORD": {"country": "IT", "name": "Italy – North zone", "iso3": "ITA", "whole_country": False,
                "lat": 45.6, "lon": 9.9, "futures": "IT", "kyos": "IT/ITNO"},
    "IT-CNOR": {"country": "IT", "name": "Italy – Centre-North zone", "iso3": "ITA", "whole_country": False,
                "lat": 43.4, "lon": 11.3, "futures": "IT", "kyos": "IT/ITCN"},
    "IT-CSUD": {"country": "IT", "name": "Italy – Centre-South zone", "iso3": "ITA", "whole_country": False,
                "lat": 41.9, "lon": 13.4, "futures": "IT", "kyos": "IT/ITCS"},
    "IT-SUD": {"country": "IT", "name": "Italy – South zone", "iso3": "ITA", "whole_country": False,
               "lat": 40.9, "lon": 15.9, "futures": "IT", "kyos": "IT/ITSU"},
    "IT-CALA": {"country": "IT", "name": "Italy – Calabria zone", "iso3": "ITA", "whole_country": False,
                "lat": 38.9, "lon": 16.5, "futures": "IT", "kyos": "IT/ITCA"},
    "IT-SICI": {"country": "IT", "name": "Italy – Sicily zone", "iso3": "ITA", "whole_country": False,
                "lat": 37.5, "lon": 14.1, "futures": "IT", "kyos": "IT/ITSI"},
    "IT-SARD": {"country": "IT", "name": "Italy – Sardinia zone", "iso3": "ITA", "whole_country": False,
                "lat": 40.1, "lon": 9.0, "futures": "IT", "kyos": "IT/ITSA"},
}
ZONE_ORDER = list(ZONES)
# Italy gets one national verdict from its reference zone (dictionary v1 section 5). The zone is
# chosen by the data on every run, never typed in: see reference_zone() below.
REFERENCE_WINDOW_YEARS = 3      # most recent complete calendar years (2023-2025 at the Nov 2026 lock)
COUNTRY_DEFAULT_ZONE = {"SWE": "SE3", "NLD": "NL", "DEU": "DE-LU", "LUX": "DE-LU", "ESP": "ES",
                        "POL": "PL", "LTU": "LT"}


def zone_label(zone: str) -> str:
    if zone not in ZONES:
        return zone
    tail = " · national reference zone" if zone.startswith("IT-") and zone == it_reference_zone() else ""
    return f"{zone} · {ZONES[zone]['name']}{tail}"


def _latest(pattern: str) -> Path:
    """Newest file in INDICATORS whose name matches `pattern` (a regex with one date group)."""
    rx = re.compile(pattern)
    hits = sorted((m.group(1), p) for p in INDICATORS.iterdir() if (m := rx.fullmatch(p.name)))
    if not hits:
        raise FileNotFoundError(f"No file matching {pattern} in {INDICATORS}")
    return hits[-1][1]


def source_name(kind: str) -> str:
    return _latest(PATTERNS[kind]).name


PATTERNS = {
    "monthly": r"gate2_monthly_(\d{4}-\d{2})\.csv",
    "yearly": r"gate2_yearly_(\d{4}-\d{2})\.csv",
    "daily": r"gate2_daily_(\d{4}-\d{2})\.csv",
    "weekly": r"gate2_weekly_(\d{4}-\d{2})\.csv",
    "monthly_vs_se3": r"gate2_monthly_vs_se3_(\d{4}-\d{2})\.csv",
    "monthly_verdicts": r"gate2_monthly_verdicts_(\d{4}-\d{2})\.csv",
    "backtest_returns": r"gate4_backtest_returns_(\d{4}-\d{2}-\d{2})\.csv",
    "backtest_summary": r"gate4_backtest_summary_(\d{4}-\d{2}-\d{2})\.csv",
    "liquidity": r"futures_liquidity_verdicts_(\d{4}-\d{2}-\d{2})\.csv",
    "liquidity_volumes": r"futures_liquidity_(\d{4}-\d{2}-\d{2})\.csv",
    "liquidity_common_dates": r"futures_liquidity_common_dates_(\d{4}-\d{2}-\d{2})\.csv",
    "churn": r"futures_churn_(\d{4}-\d{2}-\d{2})\.csv",
    "term_structure": r"futures_term_structure_(\d{4}-\d{2}-\d{2})\.csv",
    "robustness": r"futures_robustness_(\d{4}-\d{2}-\d{2})\.csv",
    "demand": r"eurostat_electricity_demand_(\d{4}-\d{2}-\d{2})\.csv",
}


def load(kind: str) -> pd.DataFrame:
    df = read_file(_latest(PATTERNS[kind])).copy()
    if kind == "monthly":
        df["date"] = pd.to_datetime(df["month"] + "-01")
    elif kind == "yearly":
        df["date"] = pd.to_datetime(df["year"].astype(str) + "-01-01")
    elif kind in ("daily", "weekly"):
        df["date"] = pd.to_datetime(df["date"])     # start of the day or of the week (Monday)
    return df


# ------------------------------------------------------- national reference zone

def reference_zone_table(country: str = "IT") -> pd.DataFrame:
    """Onshore wind energy per zone of a multi-zone country, the basis of the reference-zone rule.

    Dictionary v1 section 5: the reference zone is the zone with the most onshore wind energy over
    the most recent three calendar years (2023-2025 at the November 2026 lock). Computed here from
    the newest monthly table: annual sums over complete years only (12 valid months), then the mean
    of those years, in GWh per year. Sorted largest first; the first row is the reference zone.
    """
    m = load("monthly")
    zones = [z for z, v in ZONES.items() if v["country"] == country]
    d = m[m["zone"].isin(zones)].dropna(subset=["energy_wind_onshore_gwh"])
    full = d.groupby("year")["month"].nunique()
    last = int(full[full == 12].index.max())
    years = list(range(last - REFERENCE_WINDOW_YEARS + 1, last + 1))
    d = d[d["year"].isin(years)]
    per_year = d.groupby(["zone", "year"])["energy_wind_onshore_gwh"].agg(["sum", "count"])
    per_year = per_year[per_year["count"] == 12]
    out = per_year.groupby("zone")["sum"].agg(["mean", "count"]).rename(
        columns={"mean": "wind_gwh_yr", "count": "n_years"})
    out = out.reindex(zones).sort_values("wind_gwh_yr", ascending=False)
    out["reference"] = False
    out.iloc[0, out.columns.get_loc("reference")] = True
    out.attrs["years"] = (years[0], years[-1])
    out.index.name = "zone"
    return out


def reference_zone(country: str = "IT") -> str:
    """The national reference zone of a multi-zone country, chosen by the data."""
    return reference_zone_table(country).index[0]


def it_reference_zone() -> str:
    return reference_zone("IT")


def is_reference_zone(zone: str) -> bool:
    return zone.startswith("IT-") and zone == it_reference_zone()


def country_default_zone(iso3: str | None) -> str | None:
    """Zone to open when a whole country is clicked on the map."""
    return it_reference_zone() if iso3 == "ITA" else COUNTRY_DEFAULT_ZONE.get(iso3)


def kyos(zones: list[str]) -> pd.DataFrame:
    """KYOS Capture Rate Index, onshore wind, monthly, as a share (external check, no gate uses it)."""
    frames = []
    for z in zones:
        if z not in ZONES:
            continue
        path = KYOS_DIR / f"{ZONES[z]['kyos']}_kyos_monthly.csv"
        if path.exists():
            k = read_file(path)
            k = k[k["technology"] == "onshore"]
            frames.append(pd.DataFrame({"zone": z, "month": k["month"], "value": k["capture_rate_pct"] / 100,
                                        "date": pd.to_datetime(k["month"] + "-01")}))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["zone", "month", "value", "date"])


KYOS_SOURCE = "data/raw/kyos/ (KYOS Capture Rate Index snapshot)"


# ---------------------------------------------------------------- portfolio
def portfolio_results(exclude_crisis: bool) -> pd.DataFrame:
    """Gate 4 back-test of the zero-margin GBL contract per zone (reported, not scored).

    Mean, worst year and spread of the contract-year returns come from
    metrics/gate4_backtest.py (wind volume at V_P50, s = 40 %, no battery, no imbalance).
    This is the back-test mean over the real contract years, not the Phase 2 simulated EV.
    The app only adds the gap to SE3, a display rank and the battery spread proxy.
    """
    s = load("backtest_summary")
    s = s[s["crisis_2022"] == ("excluded" if exclude_crisis else "included")].set_index("zone")
    out = pd.DataFrame({
        "ev": s["mean_return"], "worst": s["worst_return"], "worst_year": s["worst_year"],
        "std": s["std_return"], "n_years": s["n_years"], "n_possible": s["n_years_possible"],
    })
    # Battery proxy: mean daily 4-hour spread over the recent window.
    out["spread_4h"] = recent_window().groupby("zone")["spread_4h_eur_mwh"].mean()
    # Upper bound on day-ahead arbitrage of the 25 MW / 100 MWh battery: one full
    # cycle a day at the 4-hour spread, no losses, no ancillary services.
    out["bess_ub_eur_yr"] = out["spread_4h"] * 100 * 365
    # Shown in the ranking only with enough contract years: all but one (5 of 6, or 3 of 4
    # without the crisis years), as in dictionary v1 section 0. A display rule, not a gate score.
    out["ranked"] = out["n_years"] >= out["n_possible"] - 1
    se3 = out.loc[BENCHMARK]
    out["ev_gap_pts"] = (out["ev"] - se3["ev"]) * 100
    out["worst_gap_pts"] = (out["worst"] - se3["worst"]) * 100
    out.index.name = "zone"
    return add_ranks(out.reset_index())


def add_ranks(df: pd.DataFrame) -> pd.DataFrame:
    """Rank only zones with enough contract years; the others get no rank."""
    df = df.copy()
    r = df[df["ranked"]]
    df["rank_return"] = r["ev"].rank(ascending=False, method="min")
    df["rank_risk"] = r["worst"].rank(ascending=False, method="min")
    df["rank_overall"] = ((df["rank_return"] + df["rank_risk"]) / 2).rank(method="min")
    return df


def contract_year_returns() -> pd.DataFrame:
    ret = load("backtest_returns").set_index("zone")
    cols = [c for c in ret.columns if c.startswith("return_")]
    r = ret[cols]
    r.columns = [int(c.removeprefix("return_")) for c in cols]
    return r


# ------------------------------------------------------------ monthly window
def recent_window(months: int = RECENT_MONTHS) -> pd.DataFrame:
    """The last `months` complete months in the monthly table (all zones)."""
    m = load("monthly")
    last = m["date"].max()
    first = last - pd.DateOffset(months=months - 1)
    return m[m["date"] >= first]


def recent_indicators(zone: str) -> dict:
    w = recent_window()
    z = w[w["zone"] == zone]
    return {
        "capture_rate": z["capture_rate_wind_onshore"].mean(),
        "cr_months": int(z["capture_rate_wind_onshore"].notna().sum()),
        "price": z["price_mean_eur_mwh"].mean(),
        "neg_share": z["neg_time_share_pct"].mean(),
        "spread_4h": z["spread_4h_eur_mwh"].mean(),
        "wind_gwh": z["energy_wind_onshore_gwh"].sum(),
        "first": w["month"].min(),
        "last": w["month"].max(),
    }


def gate2_verdict(zone: str, exclude_crisis: bool) -> str:
    v = load("monthly_verdicts")
    row = v[(v["zone"] == zone) & (v["crisis_2022"] == ("excluded" if exclude_crisis else "included"))]
    return row["gate2_verdict"].iloc[0] if len(row) else "ND"


def gate2_reason(zone: str, exclude_crisis: bool) -> str:
    v = load("monthly_verdicts")
    row = v[(v["zone"] == zone) & (v["crisis_2022"] == ("excluded" if exclude_crisis else "included"))]
    return str(row["reason"].iloc[0]) if len(row) and isinstance(row["reason"].iloc[0], str) else ""


def gate4_liquidity(zone: str, reference: str = GATE4_REFERENCE) -> dict:
    """The Gate 4 liquidity verdict of a zone's futures market, by default against the reference set in the table."""
    liq = load("liquidity")
    row = liq[(liq["futures_area"] == ZONES[zone]["futures"]) & (liq["reference"] == reference)]
    if not len(row):
        return {"verdict": "ND", "ratio_year": None, "reason": ""}
    r = row.iloc[0]
    return {"verdict": r["gate4_liquidity_verdict"], "ratio_year": r["ratio_year"], "reason": r.get("reason", ""),
            "scores": f"{r['score_month']} · {r['score_quarter']} · {r['score_year']}"}


# ------------------------------------------------------------ market size
# Eurostat country code per zone. National figures: SE3 reads all of Sweden, DE-LU reads
# Germany without Luxembourg (as G3-01 does), every Italian zone reads all of Italy.
DEMAND_GEO = {"SE3": "SE", "NL": "NL", "DE-LU": "DE", "ES": "ES", "PL": "PL", "LT": "LT"}
DEMAND_PROXY_NOTE = {"SE3": "all of Sweden, not SE3", "DE-LU": "Germany only", "IT": "all of Italy"}


def demand_geo(zone: str) -> str:
    return "IT" if zone.startswith("IT-") else DEMAND_GEO[zone]


def market_size(zone: str) -> dict:
    """Latest-year electricity demand by sector (ingest/eurostat_demand.py), plus the yearly series."""
    d = load("demand")
    z = d[d["geo"] == demand_geo(zone)].sort_values("year")
    if not len(z):
        return {"year": None}
    last = z.iloc[-1]
    return {
        "year": int(last["year"]), "business_twh": last["business_twh"], "total_twh": last["final_total_twh"],
        "industry_twh": last["industry_twh"], "industry_share": last["industry_share_pct"],
        "business_share": last["business_share_pct"],
        "series_business": z["business_twh"].round(1).tolist(),
        "series_industry_share": z["industry_share_pct"].round(1).tolist(),
        "first_year": int(z["year"].iloc[0]),
        "years": z["year"].astype(int).tolist(),
        "note": DEMAND_PROXY_NOTE.get("IT" if zone.startswith("IT-") else zone, ""),
    }


def futures_year_volume(zone: str) -> float | None:
    """Mean EEX Base Year futures volume per trade date over the archive window, MWh (Gate 4 input)."""
    v = load("liquidity_volumes")
    row = v[(v["futures_area"] == ZONES[zone]["futures"]) & (v["product"] == "Base") & (v["maturity_type"] == "Year")
            & (v["view"] == "all_listed") & (v["period"] == "window")]
    return float(row["avg_daily_mwh_all_days"].iloc[0]) if len(row) else None
