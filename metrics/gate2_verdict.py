"""Gate 2 verdicts for the Tier 1 screen (PW03-MV-00), anchored on SE3.

    python -m metrics.gate2_verdict                                   # latest screen file
    python -m metrics.gate2_verdict --screen data/processed/indicators/gate2_screen_2026-11-15.csv

Reads the indicator table written by ``metrics.gate2`` (one row per zone x year) and applies
``docs/methods/metric-dictionary-v1.md``, sections 2-4:

    G2-01  wind capture rate (onshore, non-negative hours), mean 2023-2025   mandatory
    G2-02  back-tested GBL return, worst contract year 2020-2025, s = 40 %   mandatory
    G2-03  battery 4 h daily spread (native step), mean 2023-2025            not mandatory

Every gap to SE3 is put on one scale: points of annual return (% of the expected PPA
payment), the same unit as the Gate 4 ES95. The battery spread is compared as a ratio to SE3.
Scores use the Market Research scale: 2 = pass, 1 = conditional, 0 = fail, ND = no data.

Writes ``data/processed/indicators/gate2_verdicts_<screen date>.csv`` (one row per zone)
and ``gate2_country_verdicts_<screen date>.csv`` (one row per country, Italy by zone rule).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IND_DIR = ROOT / "data" / "processed" / "indicators"

BENCHMARK = "SE3"
LEVEL_YEARS = (2023, 2024, 2025)            # recent, post-crisis window [choice]
MIN_LEVEL_YEARS = 2                         # of the 3 level years [choice]
CONTRACT_YEARS = tuple(range(2020, 2026))   # strike from y-1, data start 2019
MIN_CONTRACT_YEARS = 5                      # of the 6 contract years [choice]
FULL_YEARS = tuple(range(2019, 2026))       # robustness window for a KO
MIN_FULL_YEARS = 5                          # of the 7 full-window years [choice]
BASELOAD_SHARE = 0.40                       # workshop decision; 0.30 / 0.50 as sensitivity
LOW_PPA_PRICE = 5.0                         # EUR/MWh, spec v1 item 6 guard

# Tolerances in points of annual return below SE3 [choice]
PASS_PTS = 2.0
COND_PTS = 5.0
# Battery spread as a ratio to SE3 [choice]
SPREAD_PASS_RATIO = 1.0
SPREAD_COND_RATIO = 0.8

MANDATORY = ("G2-01", "G2-02")
COUNTRY_OF = {"SE3": "SE3", "NL": "NL", "DE-LU": "DE-LU", "ES": "ES", "PL": "PL", "LT": "LT"}
ITALY_PREFIX = "IT-"

CR = "capture_rate_nonneg_wind_onshore_ratio"
PRICE = "price_mean_eur_mwh"
SPREAD = "spread_4h_eur_mwh"
WIND_GWH = "energy_wind_onshore_gwh"
NEG = "neg_time_share_pct"


# --------------------------------------------------------------------------- #
# Back-test return of the zero-margin GBL contract (strike-rule v0, section 1)
# --------------------------------------------------------------------------- #
def gbl_return(p_prev: float, cr_prev: float, p_now: float, cr_now: float,
               share: float = BASELOAD_SHARE) -> float:
    """Annual GBL return for contract year y, struck on year y-1, as a share of the PPA payment.

    Strikes: P_cPPA = P(y-1), P_PPA = CR(y-1) x P(y-1). Volume = V_P50 in both years, so
    PnL = V [CR_y P_y - CR_y-1 P_y-1 - s (P_y - P_y-1)] and the PPA payment is V CR_y-1 P_y-1.
    Battery and imbalance are left out (screen only). Returns NaN if any input is missing or
    the PPA price is below the low-price guard.
    """
    vals = np.array([p_prev, cr_prev, p_now, cr_now], dtype=float)
    if np.isnan(vals).any():
        return np.nan
    p_ppa = cr_prev * p_prev
    if p_ppa < LOW_PPA_PRICE:
        return np.nan
    pnl_per_mwh = cr_now * p_now - p_ppa - share * (p_now - p_prev)
    return pnl_per_mwh / p_ppa


def backtest_returns(zone_rows: pd.DataFrame, share: float = BASELOAD_SHARE) -> pd.Series:
    """Return per contract year for one zone. ``zone_rows`` is indexed by year."""
    out = {}
    for y in CONTRACT_YEARS:
        if y - 1 not in zone_rows.index or y not in zone_rows.index:
            out[y] = np.nan
            continue
        prev, now = zone_rows.loc[y - 1], zone_rows.loc[y]
        out[y] = gbl_return(prev[PRICE], prev[CR], now[PRICE], now[CR], share)
    return pd.Series(out, name="gbl_return", dtype=float)


# --------------------------------------------------------------------------- #
# Indicators per zone
# --------------------------------------------------------------------------- #
def _level_mean(zone_rows: pd.DataFrame, col: str) -> tuple[float, int]:
    vals = zone_rows.reindex(list(LEVEL_YEARS))[col].dropna()
    n = len(vals)
    return (float(vals.mean()) if n >= MIN_LEVEL_YEARS else np.nan), n


def zone_indicators(screen: pd.DataFrame, zone: str) -> dict:
    rows = screen[screen["zone"] == zone].set_index("year").sort_index()
    cr, n_cr = _level_mean(rows, CR)
    cr_full_vals = rows.reindex(list(FULL_YEARS))[CR].dropna()
    cr_full = float(cr_full_vals.mean()) if len(cr_full_vals) >= MIN_FULL_YEARS else np.nan
    spread, n_sp = _level_mean(rows, SPREAD)
    rets = backtest_returns(rows)
    n_ret = int(rets.notna().sum())
    worst = float(rets.min()) if n_ret >= MIN_CONTRACT_YEARS else np.nan
    worst_year = int(rets.idxmin()) if n_ret >= MIN_CONTRACT_YEARS else pd.NA
    sens = {f"worst_return_s{int(s * 100)}": (float(backtest_returns(rows, s).min())
                                              if n_ret >= MIN_CONTRACT_YEARS else np.nan)
            for s in (0.30, 0.50)}
    price_lvl, _ = _level_mean(rows, PRICE)
    neg_lvl, _ = _level_mean(rows, NEG)
    wind_lvl, _ = _level_mean(rows, WIND_GWH)
    p = rows[PRICE].reindex(range(2019, 2026))
    drift = (p / p.shift(1) - 1).loc[list(CONTRACT_YEARS)]
    return {
        "zone": zone,
        "g2_01_capture_rate": cr, "n_years_g2_01": n_cr,
        "g2_01_capture_rate_full": cr_full, "n_years_g2_01_full": len(cr_full_vals),
        "g2_02_worst_return": worst, "g2_02_worst_contract_year": worst_year,
        "n_contract_years_g2_02": n_ret,
        "g2_03_spread_4h_eur_mwh": spread, "n_years_g2_03": n_sp,
        **sens,
        "mean_return_2020_2025": float(rets.mean()) if n_ret >= MIN_CONTRACT_YEARS else np.nan,
        **{f"return_{y}": rets.get(y, np.nan) for y in CONTRACT_YEARS},
        # context only, not scored
        "ctx_price_mean_2023_2025": price_lvl,
        "ctx_neg_time_share_2023_2025_pct": neg_lvl,
        "ctx_neg_time_share_2025_pct": rows[NEG].get(2025, np.nan),
        "ctx_price_drift_std": float(drift.std()) if drift.notna().sum() >= 2 else np.nan,
        "ctx_wind_onshore_gwh_2023_2025": wind_lvl,
    }


# --------------------------------------------------------------------------- #
# Scores (2 / 1 / 0 / ND) and gate verdict
# --------------------------------------------------------------------------- #
def score_points(gap_pts: float) -> str:
    """Gap to SE3 in points of return (positive = better than SE3)."""
    if pd.isna(gap_pts):
        return "ND"
    if gap_pts >= -PASS_PTS:
        return "2"
    if gap_pts >= -COND_PTS:
        return "1"
    return "0"


def score_ratio(ratio: float) -> str:
    if pd.isna(ratio):
        return "ND"
    if ratio >= SPREAD_PASS_RATIO:
        return "2"
    if ratio >= SPREAD_COND_RATIO:
        return "1"
    return "0"


def gate_verdict(scores: dict[str, str]) -> str:
    """Same reading as the Gate 1/3/5 checklist v1, with Gate 2's predefined KO.

    FAIL: a mandatory indicator scores 0 (the predefined Gate 2 KO).
    CONDITIONAL: a mandatory indicator scores 1 or ND, or a non-mandatory one scores 0.
    PASS: every mandatory indicator scores 2 and no non-mandatory indicator scores 0.
    A non-mandatory ND is recorded but does not block a pass.
    """
    mand = [scores[k] for k in MANDATORY]
    other = [v for k, v in scores.items() if k not in MANDATORY]
    if "0" in mand:
        return "FAIL"
    if any(v in ("1", "ND") for v in mand) or "0" in other:
        return "CONDITIONAL"
    return "PASS"


def score_zones(ind: pd.DataFrame) -> pd.DataFrame:
    bench = ind.set_index("zone").loc[BENCHMARK]
    ind = ind.copy()
    ind["gap_pts_g2_01"] = (ind["g2_01_capture_rate"] / bench["g2_01_capture_rate"] - 1) * 100
    ind["gap_pts_g2_02"] = (ind["g2_02_worst_return"] - bench["g2_02_worst_return"]) * 100
    ind["ratio_g2_03"] = ind["g2_03_spread_4h_eur_mwh"] / bench["g2_03_spread_4h_eur_mwh"]
    ind["gap_pts_g2_01_full"] = (ind["g2_01_capture_rate_full"]
                                 / bench["g2_01_capture_rate_full"] - 1) * 100
    # A KO (score 0) on the recent window stands only if the full window also scores 0;
    # otherwise the indicator is held at 1 (conditional) and flagged [choice].
    recent = ind["gap_pts_g2_01"].map(score_points)
    full = ind["gap_pts_g2_01_full"].map(score_points)
    ind["flag_ko_not_robust_g2_01"] = (recent == "0") & (full != "0")
    ind["score_G2-01"] = recent.where(~ind["flag_ko_not_robust_g2_01"], "1")
    ind["score_G2-02"] = ind["gap_pts_g2_02"].map(score_points)
    ind["score_G2-03"] = ind["ratio_g2_03"].map(score_ratio)
    ind["gate2_verdict"] = [
        gate_verdict({"G2-01": a, "G2-02": b, "G2-03": c})
        for a, b, c in zip(ind["score_G2-01"], ind["score_G2-02"], ind["score_G2-03"])
    ]
    return ind


def country_table(zones: pd.DataFrame) -> pd.DataFrame:
    """One row per country. Italy = its reference zone (most onshore wind energy, 2023-2025)."""
    rows = []
    z = zones.set_index("zone")
    for zone, country in COUNTRY_OF.items():
        if zone in z.index:
            rows.append({"country": country, "scored_zone": zone, "rule": "single zone",
                         **z.loc[zone].to_dict()})
    it = zones[zones["zone"].str.startswith(ITALY_PREFIX)]
    if not it.empty:
        ref = it.sort_values("ctx_wind_onshore_gwh_2023_2025", ascending=False).iloc[0]
        others = it[it["zone"] != ref["zone"]]
        note = "; ".join(f"{r.zone}={r.gate2_verdict}" for r in others.itertuples())
        rows.append({"country": "IT", "scored_zone": ref["zone"],
                     "rule": f"reference zone (largest onshore wind). Other zones: {note}",
                     **ref.drop("zone").to_dict()})
    order = ["SE3", "NL", "DE-LU", "ES", "IT", "PL", "LT"]
    out = pd.DataFrame(rows)
    out["country"] = pd.Categorical(out["country"], order, ordered=True)
    return out.sort_values("country").reset_index(drop=True)


def latest_screen() -> Path:
    files = sorted(IND_DIR.glob("gate2_screen_*.csv"))
    if not files:
        raise FileNotFoundError(f"no gate2_screen_*.csv in {IND_DIR}")
    return files[-1]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--screen", type=Path, default=None)
    args = ap.parse_args(argv)
    path = args.screen or latest_screen()
    screen = pd.read_csv(path)
    ind = pd.DataFrame([zone_indicators(screen, z) for z in sorted(screen["zone"].unique())])
    zones = score_zones(ind)
    stamp = path.stem.replace("gate2_screen_", "")
    zones.to_csv(IND_DIR / f"gate2_verdicts_{stamp}.csv", index=False)
    countries = country_table(zones)
    countries.to_csv(IND_DIR / f"gate2_country_verdicts_{stamp}.csv", index=False)
    cols = ["country", "scored_zone", "g2_01_capture_rate", "gap_pts_g2_01",
            "g2_02_worst_return", "g2_02_worst_contract_year", "gap_pts_g2_02",
            "g2_03_spread_4h_eur_mwh", "ratio_g2_03",
            "score_G2-01", "score_G2-02", "score_G2-03", "flag_ko_not_robust_g2_01",
            "gate2_verdict"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(f"screen file: {path.name}")
        print(countries[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
