"""Gate thresholds calibrated on Flower's live markets (PW02-MV-03).

Implements ``docs/methods/gate-thresholds-v0.md``:

* per metric, thresholds are set from the calibration markets (default SE, FI, DK, DE);
* every market gets a score on the checklist-v1 scale: 2 pass, 1 conditional, 0 fail, ND;
* scores roll up to a gate verdict PASS / CONDITIONAL / FAIL (checklist v1, section 1.3);
* Flower's own ratings of the calibration markets are used as a check on the rule.

Run on a table:

    python -m metrics.gate_thresholds --values values.csv --spec spec.csv \
        --calibration SE3 FI DK1 DE-LU [--ratings ratings.csv] [--out scores.csv]

``values.csv``  columns: market, metric, value          (long format, empty value = missing)
``spec.csv``    columns: metric, gate, direction, mandatory, ko
                direction is "higher", "lower" or "band"; mandatory and ko are true/false
``ratings.csv`` columns: market, rating [, metric]      (higher rating = better market)
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

K_SPREAD = 0.25  # [choice] share of the calibration spread used as margin
FLOOR = 0.05  # [choice] minimum margin, as a share of the threshold value
MIN_CALIBRATION = 3  # [choice] valid calibration values needed to set a threshold
EPS = 1e-9  # comparison tolerance, so a market exactly on the threshold passes

ND = "ND"
DIRECTIONS = ("higher", "lower", "band")


@dataclass(frozen=True)
class Threshold:
    """Pass and conditional limits for one metric. ``None`` means no limit on that side."""

    metric: str
    direction: str
    n_calibration: int
    pass_lo: float | None = None
    pass_hi: float | None = None
    cond_lo: float | None = None
    cond_hi: float | None = None

    @property
    def is_set(self) -> bool:
        return self.n_calibration >= MIN_CALIBRATION


def _margin(spread: float, edge: float, k: float, floor: float) -> float:
    return max(k * spread, floor * abs(edge))


def set_threshold(
    metric: str,
    calibration_values: pd.Series,
    direction: str,
    k: float = K_SPREAD,
    floor: float = FLOOR,
) -> Threshold:
    """Thresholds from the calibration markets' values of one metric (method section 1-3)."""
    if direction not in DIRECTIONS:
        raise ValueError(f"{metric}: direction must be one of {DIRECTIONS}, got {direction!r}")
    v = pd.to_numeric(calibration_values, errors="coerce").dropna()
    n = len(v)
    if n < MIN_CALIBRATION:
        return Threshold(metric, direction, n)
    lo, hi = float(v.min()), float(v.max())
    spread = hi - lo
    if direction == "higher":  # weakest = lowest value
        d = _margin(spread, lo, k, floor)
        return Threshold(metric, direction, n, pass_lo=lo, cond_lo=lo - d)
    if direction == "lower":  # weakest = highest value
        d = _margin(spread, hi, k, floor)
        return Threshold(metric, direction, n, pass_hi=hi, cond_hi=hi + d)
    # band: the calibration range passes, a margin on each side is conditional
    return Threshold(
        metric,
        direction,
        n,
        pass_lo=lo,
        pass_hi=hi,
        cond_lo=lo - _margin(spread, lo, k, floor),
        cond_hi=hi + _margin(spread, hi, k, floor),
    )


def _inside(x: float, lo: float | None, hi: float | None) -> bool:
    return (lo is None or x >= lo - EPS) and (hi is None or x <= hi + EPS)


def score(value: float | None, thr: Threshold) -> int | str:
    """2 pass, 1 conditional, 0 fail, ND if the value or the threshold is missing."""
    if not thr.is_set or value is None or (isinstance(value, float) and math.isnan(value)):
        return ND
    if _inside(value, thr.pass_lo, thr.pass_hi):
        return 2
    if _inside(value, thr.cond_lo, thr.cond_hi):
        return 1
    return 0


def _truthy(x) -> bool:
    return str(x).strip().lower() in {"true", "1", "yes", "y"}


def score_table(values: pd.DataFrame, spec: pd.DataFrame, calibration: list[str]) -> pd.DataFrame:
    """Score every market on every metric in ``spec``.

    ``values`` is long format (market, metric, value). Returns one row per market x metric
    with the threshold used, so every score can be traced back.
    """
    wide = values.pivot_table(index="market", columns="metric", values="value", aggfunc="first")
    missing_cal = [m for m in calibration if m not in wide.index]
    if missing_cal:
        raise ValueError(f"calibration markets not in the table: {missing_cal}")
    rows = []
    for s in spec.itertuples(index=False):
        col = wide[s.metric] if s.metric in wide.columns else pd.Series(index=wide.index, dtype=float)
        thr = set_threshold(s.metric, col.reindex(calibration), s.direction)
        for market, value in col.items():
            v = None if pd.isna(value) else float(value)
            rows.append(
                {
                    "market": market,
                    "gate": s.gate,
                    "metric": s.metric,
                    "direction": s.direction,
                    "mandatory": _truthy(s.mandatory),
                    "ko": _truthy(s.ko),
                    "is_calibration": market in calibration,
                    "value": v,
                    "pass_lo": thr.pass_lo,
                    "pass_hi": thr.pass_hi,
                    "cond_lo": thr.cond_lo,
                    "cond_hi": thr.cond_hi,
                    "n_calibration": thr.n_calibration,
                    "score": score(v, thr),
                }
            )
    return pd.DataFrame(rows)


def gate_verdict(scores: pd.DataFrame) -> str:
    """Verdict for one market and one gate (checklist v1, section 1.3).

    FAIL         a metric marked as KO scores 0.
    CONDITIONAL  a mandatory metric scores 0 or 1 or is ND, or a non-mandatory metric scores 0.
    PASS         otherwise. A non-mandatory ND is recorded but does not block a pass.
    """
    s = scores["score"]
    if ((s == 0) & scores["ko"]).any():
        return "FAIL"
    mand = scores["mandatory"]
    if (mand & s.isin([0, 1, ND])).any() or ((~mand) & (s == 0)).any():
        return "CONDITIONAL"
    return "PASS"


def verdicts(scored: pd.DataFrame) -> pd.DataFrame:
    out = [
        {"market": m, "gate": g, "verdict": gate_verdict(grp)}
        for (m, g), grp in scored.groupby(["market", "gate"], sort=True)
    ]
    return pd.DataFrame(out)


def ratings_check(calibration_values: pd.Series, ratings: pd.Series, direction: str) -> dict:
    """Do Flower's ratings of its live markets agree with the data on this metric? (method §5)

    ``agree``          the data-weakest market is among the lower-rated half, and the rank
                       correlation between data and ratings is not negative.
    ``review``         either condition fails. Goes on the sign-off agenda; the threshold is
                       not changed by it.
    ``no_information`` band metric, fewer than 3 markets with both numbers, or equal ratings.
    """
    df = pd.DataFrame({"v": pd.to_numeric(calibration_values, errors="coerce"), "r": ratings}).dropna()
    if direction == "band" or len(df) < MIN_CALIBRATION or df["r"].nunique() < 2:
        return {"result": "no_information", "rho": None, "weakest": None}
    good = df["v"] if direction == "higher" else -df["v"]
    weakest = good.idxmin()
    n_low = math.ceil(len(df) / 2)
    cutoff = df["r"].sort_values().iloc[n_low - 1]  # ties at the cutoff count as low-rated
    in_low = df.loc[weakest, "r"] <= cutoff
    rho = float(good.rank().corr(df["r"].rank()))  # Spearman = Pearson on ranks
    ok = in_low and not (rho < -EPS)
    return {"result": "agree" if ok else "review", "rho": rho, "weakest": weakest}


def ratings_report(
    values: pd.DataFrame, spec: pd.DataFrame, calibration: list[str], ratings: pd.DataFrame
) -> pd.DataFrame:
    wide = values.pivot_table(index="market", columns="metric", values="value", aggfunc="first")
    rows = []
    for s in spec.itertuples(index=False):
        if "metric" in ratings.columns and (ratings["metric"] == s.metric).any():
            r = ratings[ratings["metric"] == s.metric].set_index("market")["rating"]
        elif "metric" in ratings.columns:
            r = ratings[ratings["metric"].isna()].set_index("market")["rating"]
        else:
            r = ratings.set_index("market")["rating"]
        col = wide[s.metric] if s.metric in wide.columns else pd.Series(dtype=float)
        res = ratings_check(col.reindex(calibration), r.reindex(calibration), s.direction)
        rows.append({"metric": s.metric, **res})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--values", type=Path, required=True)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--calibration", nargs="+", required=True)
    p.add_argument("--ratings", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    values, spec = pd.read_csv(a.values), pd.read_csv(a.spec)
    scored = score_table(values, spec, a.calibration)
    ver = verdicts(scored)
    print(ver.pivot(index="market", columns="gate", values="verdict").to_string())
    if a.ratings:
        print(ratings_report(values, spec, a.calibration, pd.read_csv(a.ratings)).to_string(index=False))
    if a.out:
        scored.to_csv(a.out, index=False)
        ver.to_csv(a.out.with_name(a.out.stem + "_verdicts.csv"), index=False)


if __name__ == "__main__":
    main()
