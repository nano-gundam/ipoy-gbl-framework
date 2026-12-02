# Metric dictionary v1: Gate 2 indicators, zone rule and thresholds

Task: PW03-MV-00 · Builds on `metric-dictionary-v0.md` (PW01-MV-03) and `gate-thresholds-v0` (PW02-MV-03) · For: Coding & Data (Fernando Monárdez), Market Research (Xiao) · Status: **v1 for the 30 Nov 2026 data lock**
Code: `metrics/gate2_verdict.py` · Tests: `tests/test_gate2_verdict.py` (33 pass) · Results: `data/processed/indicators/gate2_verdicts_2026-11-15.csv`, `gate2_country_verdicts_2026-11-15.csv`

v0 defined everything Coding should calculate. v1 says which of those numbers Gate 2 actually uses for a **wind + baseload + battery** book, how they are scored against SE3, and how a country with several zones gets one verdict. Calculation rules for the underlying columns (section 0 and sections 1–5 of v0) stay as they are and are frozen at the lock. **[choice]** marks what can still be pushed back on.

## 0. Shared rules

Unchanged from v0 section 0 (ENTSO-E inputs, CET/CEST delivery days, 98% valid-year rule, sample std, strict "below zero"). One change: **wind means onshore only** (PSR B19). Offshore is out of scope, so for NL and DE-LU the onshore capture rate is not the full wind capture rate, and the columns are named `*_wind_onshore_*`.

Two windows are used:

- **Level window, 2023–2025.** The three most recent full years, after the 2021–22 crisis. At least 2 of 3 years must be valid, otherwise ND **[choice]**.
- **Contract years, 2020–2025.** For the back-test: each year struck on the year before. At least 5 of 6 must be valid, otherwise ND **[choice]**.

## 1. Kept and dropped

| v0 column | v1 | Why |
|---|---|---|
| `capture_rate_nonneg_wind_onshore_ratio` | **Kept: G2-01** (mandatory) | Sets what the PPA leg earns and the shape cost of the baseload leg. It is the capture rate in Flower's own PnL formula |
| `price_mean_eur_mwh` + capture rate, combined | **Kept: G2-02** (mandatory) | The back-test return of the contract, struck as the strike rule says. It is the only indicator that measures the risk the book actually carries |
| `spread_4h_eur_mwh` (native step) | **Kept: G2-03** (not mandatory) | Upper bound on day-ahead arbitrage for the 4-hour battery |
| `neg_time_share_pct` | Context, not scored | No clear direction for this book. The PPA pays nothing in negative hours, while the baseload leg *gains* in them. It is a warning sign of capture-rate erosion, which G2-01 already scores |
| `price_mean_*` (level, seasons) | Context, not scored | Price level has no better direction. Both strikes follow it, and the return already divides it out |
| `price_std_hourly_eur_mwh`, `price_std_daily_change_eur_mwh` | Dropped | In EUR, so high-price zones look riskier just for being expensive. For GBL the risk that matters is the year-on-year move (G2-02). For the battery, it is the spread (G2-03) |
| `spread_2h_*`, `spread_*_hourly` | Dropped | The battery is 4-hour. The hourly version stays in the file only to explain the Oct 2025 step change |
| solar capture columns | Dropped | No solar in the reference portfolio |

## 2. The three scored indicators

### G2-01 Wind capture rate (mandatory)

  G2-01(z) = mean over y ∈ {2023, 2024, 2025} of `capture_rate_nonneg_wind_onshore_ratio`(z, y)

Higher is better. **Gap to SE3 in points of return:** gap = (G2-01(z) / G2-01(SE3) − 1) × 100. A capture rate 5% lower than SE3's cuts the PPA leg's income by about 5% of the PPA payment, so this ratio lands on the same scale as the return.

**Robustness check for a KO.** The same gap is also computed on the full window 2019–2025 (at least 5 of 7 years). A score of 0 on the level window stands only if the full window also scores 0. Otherwise the indicator is held at 1 and `flag_ko_not_robust_g2_01` = true **[choice]**. The checklist v1 rule says a KO needs sufficient evidence. A fail that depends on which three years you pick does not meet that rule.

### G2-02 Back-tested GBL return, worst contract year (mandatory)

For each contract year y = 2020…2025, with P̄ = `price_mean_eur_mwh` and CR = `capture_rate_nonneg_wind_onshore_ratio`:

  g_y = P̄_y / P̄_y−1 − 1

  r_y = (CR_y / CR_y−1) × (1 + g_y) − 1 − s × g_y / CR_y−1,  s = 0.40

  G2-02(z) = min over y of r_y

This is the return of a zero-margin GBL contract struck as `reference-portfolio-spec-v1.md` section 3 says, with the PPA payment as the denominator (spec item 6). It holds the wind volume at V_P50 and leaves out the battery and imbalance, so it is a screen, not the Gate 4 result. Empty if a strike or delivery value is missing, or if P_PPA < 5 EUR/MWh. Higher (less negative) is better. **Gap** = (G2-02(z) − G2-02(SE3)) × 100 points. Also reported: every r_y, the mean, and the worst year at s = 0.30 and 0.50.

### G2-03 Battery 4-hour spread (not mandatory)

  G2-03(z) = mean over y ∈ {2023, 2024, 2025} of `spread_4h_eur_mwh`(z, y)

Native step (15-minute from Oct 2025). Higher is better. Compared as a ratio to SE3. It ignores ancillary services, efficiency and the order of charge and discharge, so it ranks zones and does not value the battery.

## 3. Context columns (shown, not scored)

`ctx_price_mean_2023_2025`, `ctx_neg_time_share_2023_2025_pct`, `ctx_neg_time_share_2025_pct`, `ctx_price_drift_std` (sample std of g_y, 2020–2025), `ctx_wind_onshore_gwh_2023_2025`. Market Research cites these. It does not re-score them (checklist v1, "Gate 2 boundary").

## 4. Thresholds, scores and the Gate 2 verdict

**Anchor.** SE3 is the market where Flower already runs a GBL book, so SE3-level economics are by definition acceptable. A zone passes an indicator if it is no worse than SE3 by more than a small tolerance. SE3 passes by construction.

| Indicator | Score 2 (pass) | Score 1 (conditional) | Score 0 (fail) | ND |
|---|---|---|---|---|
| G2-01, G2-02 (gap in points of return) | gap ≥ −2 | −5 ≤ gap < −2 | gap < −5 | too few valid years |
| G2-03 (ratio to SE3) | ≥ 1.00 | 0.80–1.00 | < 0.80 | too few valid years |

2 and 5 points **[choice]**: 5 points carries over the 5% floor of the PW02-MV-03 rule (δ ≥ 0.05 × |value|). 2 points is a narrow band, so that rounding and small data differences do not decide a verdict. Both are judgment calls for Flower to confirm (Q-F1). The same two numbers apply to Gate 4.

**Gate 2 verdict** (same reading as checklist v1, section 1.3):

- **FAIL**: a mandatory indicator scores 0 after the robustness check. This is Gate 2's predefined KO.
- **CONDITIONAL**: a mandatory indicator scores 1 or ND, or G2-03 scores 0.
- **PASS**: both mandatory indicators score 2 and G2-03 does not score 0. A G2-03 ND is recorded but does not block a pass.

**All gates on one scale.**

| | Gate 1, 3, 5 (Market Research checklist v1) | Gate 2 (this note) | Gate 4 (spec v1 §4.4, proposal) |
|---|---|---|---|
| Item scores | 2 / 1 / 0 / ND | 2 / 1 / 0 / ND | 2 / 1 / 0 / ND |
| Verdicts | PASS / CONDITIONAL / FAIL | PASS / CONDITIONAL / FAIL | PASS / CONDITIONAL / FAIL |
| ND counts as | Not zero. A mandatory ND means CONDITIONAL | Same | Same |
| FAIL only on | Predefined hard KO (G1-01, G1-07) | Predefined KO: robust 0 on G2-01 or G2-02 | ES95 more than 5 points below SE3 |
| Anchor | Fixed anchors (e.g. 20 / 80 TWh) | SE3 | SE3 |

This replaces the PW02-MV-03 rule, which used four calibration markets and failed a gate on any single metric.

## 5. Zone rule

- **Single-zone countries** (NL, DE-LU, ES, PL, LT) and the benchmark SE3 are scored on their one zone.
- **Italy** (7 zones) gets **one national verdict, taken from its reference zone**: the zone with the most onshore wind energy over 2023–2025 (`ctx_wind_onshore_gwh_2023_2025`). Today that is **IT-SUD** (9.4 TWh/yr, next is IT-CSUD at 4.5). It is chosen by the data and recomputed on every run, never typed in. All seven zones are scored and listed beside it. If another zone with at least 1 TWh/yr of onshore wind scores better, it is named as upside. This matches checklist v1: one Italy scorecard with a seven-zone scan in the evidence cell. Open point: Italian baseload customers have bought at the national PUN, so the cPPA leg may carry a zone-vs-PUN basis that this rule does not see (Q-F3).
- **Future multi-zone countries** (DK, NO, SE outside the benchmark) use the same reference-zone rule.

## 6. Results on the 15 Nov screen (`gate2_screen_2026-11-15.csv`)

| Country (zone) | G2-01 capture rate | gap | G2-02 worst year | gap | G2-03 4h spread | × SE3 | Scores | **Gate 2** |
|---|---|---|---|---|---|---|---|---|
| SE3 (benchmark) | 0.884 | 0.0 | −35.6% (2020) | 0.0 | 53.1 €/MWh | 1.00 | 2 · 2 · 2 | **PASS** |
| NL | 0.932 | +5.5 | −25.5% (2023) | +10.0 | 93.2 | 1.75 | 2 · 2 · 2 | **PASS** |
| DE-LU | 0.903 | +2.1 | −18.3% (2023) | +17.3 | 90.2 | 1.70 | 2 · 2 · 2 | **PASS** |
| ES | 0.923 | +4.5 | −32.5% (2023) | +3.1 | 68.8 | 1.29 | 2 · 2 · 2 | **PASS** |
| IT (IT-SUD) | 0.949 | +7.3 | −31.3% (2023) | +4.3 | 67.7 | 1.28 | 2 · 2 · 2 | **PASS** |
| PL | 0.922 | +4.4 | −13.5% (2023) | +22.1 | 88.4 | 1.66 | 2 · 2 · 2 | **PASS** |
| LT | 0.837 | **−5.3** | −26.7% (2023) | +8.9 | 116.0 | 2.18 | 1* · 2 · 2 | **CONDITIONAL** |

\* Scores 0 on 2023–2025, but +1.3 on 2019–2025, so the KO is not robust.

**Italy, all zones:** NORD, CNOR, CSUD, SICI and SUD pass. CALA and SARD are CONDITIONAL only because G2-02 is ND: CALA has existed only since 2021, and SARD is missing 2024 wind data.

**Reading the results.**

- **DE-LU passes all three** (quality bar met). Its onshore capture rate (0.903) is above SE3's. Its worst back-test year (2023, −18%) is milder than SE3's (2020, −36%). Its spread is 1.7× SE3's. Caveat: onshore only, and DE-LU has 6.6% negative-price time in 2025 (context).
- **LT is CONDITIONAL: capture-rate erosion.** Onshore output went from 1.4 TWh (2019) to 3.8 TWh (2025), and the capture rate fell from 0.85 (2023) to 0.83 (2025). The trend is the risk. The written condition: Gate 5 evidence on further wind build-out (G5-01) and the battery and flexibility pipeline (G5-02) decides whether the fall continues. Without the robustness rule, LT would be FAIL.
- **SE3 is a lenient anchor on G2-02 and G2-03.** Its worst year (−36%, from the 2020 price collapse) and its spread are the weakest of the seven markets. So these two indicators separate little today, and capture rate is the real discriminator. This is the meaning of "anchored on SE3": as good as the risk Flower already accepts. If Flower wants a stricter bar, the tolerances, not the method, should change (Q-F1).
- Sensitivity: at s = 0.30 and 0.50 every G2-02 score stays 2.
- Worst year for every candidate is contract year 2023: struck on 2022 crisis prices and delivered after they fell. This is price drift, not a data error.

## 7. Test cases

`tests/test_gate2_verdict.py`: zero-margin identity, +10% price, capture fall (strike-rule appendix, to 1e-6), score boundaries at −2 / −5 points and 1.0 / 0.8, the verdict table, the robust-KO rule, SE3 always passing, Italy picking its largest-wind zone. Hand check DE-LU 2023: P_PPA = 0.727 × 235.446 = 171.17; PnL per MWh = 0.881 × 95.175 − 171.17 + 0.4 × 140.27 = −31.21; return −0.182.

## 8. Open points

See `PW03-MV-00_explainer_and_questions.md` for the full question list.
