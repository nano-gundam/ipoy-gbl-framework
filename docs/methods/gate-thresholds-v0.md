# Gate thresholds v0: how pass, conditional and fail are set

Task: PW02-MV-03 · Method & Validation · For: Flower sign-off (30 Nov 2026), Lingyu Qi (apply), Wenhao Gu (metrics)
Code: `metrics/gate_thresholds.py` · Test: `tests/test_gate_thresholds.py` (made-up numbers, 34 pass)
Inputs: `metric-dictionary-v0.md` (PW01-MV-03), `docs/sources/gate-checklists-v1.md`, Flower's ratings of its live markets (9 Oct, Aida's log). **[choice]** marks what Flower can still change.

## 1. The rule

Flower already sells in Sweden, Finland, Denmark and Germany, so these four are the **calibration markets**. Any rule that fails one of them is wrong. For each numeric gate metric:

| Score | Higher is better | Lower is better |
|---|---|---|
| **2 pass** | value ≥ weakest calibration value *w* | value ≤ *w* |
| **1 conditional** | *w* − δ ≤ value < *w* | *w* < value ≤ *w* + δ |
| **0 fail** | value < *w* − δ | value > *w* + δ |
| **ND** | value missing, or the threshold could not be set | same |

*w* is the lowest calibration value when higher is better, and the highest when lower is better. Calibration markets therefore score 2 (or ND) by construction. A value exactly on a limit takes the better score. ND is never zero.

**Zones.** One row per market. For Sweden and Denmark use the reference zone, the zone with the most onshore wind energy (same rule as metric-dictionary v1 §5). Lingyu lists which row stands for each calibration market with `--calibration`, e.g. `SE3 FI DK1 DE-LU`.

## 2. The margin δ

  δ = max( 0.25 × (best − weakest calibration value), 0.05 × |*w*| ) **[choice: 0.25 and 0.05]**

- **0.25 × spread.** The band scales with how far apart Flower's own markets already are. A metric where they differ a lot gets a wider band.
- **5% floor.** If the four markets are nearly equal, the spread is near zero. Without a floor, a rounding difference would turn a pass into a fail.
- If *w* = 0 and the spread is 0, δ = 0 and there is no conditional band. This is flagged in review, not patched.
- A threshold needs at least **3 of the 4** calibration values **[choice]**. With fewer, the metric is ND for every market and goes back to Coding.

## 3. Metrics with no better direction (e.g. volatility)

The range from the lowest to the highest calibration value passes, because Flower already lives with all of it. Up to δ outside it on either side is conditional (δ worked out from the nearer edge). Further out is fail. If Flower says one side is actually harmless (e.g. low volatility), the metric becomes "lower is better" in the spec. That is a one-line change, not a new rule **[choice]**.

## 4. From metric scores to a gate verdict

Same scale and reading as checklist v1 §1.3, so all gates speak one language:

- **FAIL**: a metric that Flower has pre-defined as a KO scores 0.
- **CONDITIONAL**: a mandatory metric scores 0 or 1, or is ND; or a non-mandatory metric scores 0.
- **PASS**: everything else. A non-mandatory ND is recorded but does not block a pass.

This replaces the 25 Oct draft's "fail if any metric fails". One weak non-KO number should not end a market.

## 5. Flower's ratings as the check

The rule uses data only. Flower's qualitative ratings of its four markets (9 Oct) test whether the data ranks the markets the way Flower experiences them. Ratings go in as numbers, higher = better (e.g. strong 3, fine 2, weak 1), overall or per metric. For each metric:

- **agree**: the data-weakest market is in the lower-rated half (ties count as lower), *and* the rank correlation between data and ratings is not negative.
- **review**: either condition fails. The metric goes on the sign-off agenda: either the metric measures something Flower doesn't care about, or the rating needs a second look. **The check never moves a threshold.**
- **no_information**: band metrics, equal ratings, or fewer than 3 markets with both numbers.

## 6. Test on made-up numbers

| Market | capture rate (higher) | neg. price time % (lower) | volatility (band) | 4h spread (higher) | Gate verdict |
|---|---|---|---|---|---|
| SE / FI / DK / DE | 0.88 / 0.80 / 0.85 / 0.90 | 2 / 4 / 6 / 8 | 20 / 30 / 35 / 40 | 50 / – / 70 / 90 | all PASS |
| Pass / cond. limit | ≥ 0.80 / ≥ 0.76 | ≤ 8 / ≤ 9.5 | 20–40 / 15–45 | ≥ 50 / ≥ 40 | |
| AA | 0.82 → 2 | 3 → 2 | 25 → 2 | 60 → 2 | PASS |
| BB | 0.78 → 1 | 9 → 1 | 44 → 1 | – → ND | CONDITIONAL |
| CC | 0.70 → 0 (KO) | 12 → 0 | 10 → 0 | 45 → 1 | FAIL |

Capture rate is mandatory and KO, the others are neither. δ: capture rate max(0.025, 0.040) = 0.04; negative time max(1.5, 0.4) = 1.5; volatility 5 each side; spread max(10, 2.5) = 10 (FI missing, 3 values remain). Made-up ratings SE 5, FI 2, DK 3, DE 4 give: capture rate **agree** (ρ = 0.8), negative time **review** (DE weakest but rated 4), spread **review** (SE weakest but rated 5), volatility **no_information**.

## 7. Applying it to Lingyu's table

```
python -m metrics.gate_thresholds --values values.csv --spec spec.csv \
    --calibration SE3 FI DK1 DE-LU --ratings ratings.csv --out scores.csv
```

`values.csv`: market, metric, value. `spec.csv`: metric, gate, direction (higher / lower / band), mandatory, ko. `ratings.csv`: market, rating, optional metric. Output: one scored row per market × metric with the limits used, plus a verdict file.

## 8. For Flower to confirm

1. 0.25 × spread and the 5% floor. 2. Which metrics are mandatory and which are KO. 3. For volatility-type metrics, whether either side is harmless. 4. The ratings from 9 Oct as numbers (log still to be attached).

*Later note:* for Gate 2, metric-dictionary v1 (PW03-MV-00) anchors on SE3 alone with fixed 2 / 5-point bands. Its 5-point band comes from the 5% floor here. This rule stays the default for any numeric gate metric that has no anchor of its own.
