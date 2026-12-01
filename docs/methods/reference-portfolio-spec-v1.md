# Reference portfolio specification v1 (strike rule folded in)

Task: PW03-MV-00 · Builds on PW02-MV-05 (spec v0, Wenhao Gu) and PW02-MV-04 (strike rule v0) · For: Coding & Data (Fernando Monárdez) · Status: **v1 for the 30 Nov 2026 data lock**
Path in repo: `docs/methods/reference-portfolio-spec-v1.md` · Replaces `reference-portfolio-spec-v0.md` and `strike-rule-v0.md`

We run the same portfolio in every zone, so that any difference in results comes from the market and not from the portfolio. v1 records what the definitions workshop decided, folds in the strike rule, and defines the three Gate 4 results: EV, ES95 and the implied risk premium. **[choice]** marks what the team can still push back on. Everything else is frozen at the lock. After the lock, a change needs a new version number and a note in the change log at the end.

## 1. What changed since v0

| Item | v0 | v1 | Decided by |
|---|---|---|---|
| Wind | 100 MW, onshore + offshore zone profile | **100 MW onshore only**. Offshore is out of scope | PW03 brief |
| Battery | 25 MW / 100 MWh proposed, 100 MW / 400 MWh flagged | **25 MW / 100 MWh (4 h)** | Workshop |
| Baseload share s | 40% proposed | **40%**, with 30% and 50% as sensitivities | Workshop |
| Strike rule | Separate note (MV-04) | **Folded in as section 3**, as proposed | Workshop |
| Risk measure | ES95 on annual return, proposed | **ES95 on annual return**, defined in section 4 | Workshop |
| Benchmark | SE3, proposed | **SE3**. Every threshold is anchored on it | Workshop, Flower 9 and 16 Oct |
| Solar | Open question 1 | Out: the decided portfolio names wind and a battery only | Workshop |

## 2. The specification (frozen)

| # | Parameter | Value | Note |
|---|---|---|---|
| 1 | Wind | 100 MW onshore. Hourly output W_h = `gen_wind_onshore_mw`(z, h) × 100 / `cap_wind_onshore_mw`(z, y) | ENTSO-E 16.1.B&C, PSR B19, scaled by 14.1.A B19 capacity of the year. Capacity describes the start of the year, so output is slightly overstated in fast-growing zones (LT, PL) |
| 2 | Expected output V_P50 | Median annual energy of the scaled profile over 2019–2025, valid years only (98% rule, dictionary 0.4) | One value per zone, fixed for all contract years |
| 3 | Baseload share s | 0.40. Sensitivities 0.30 and 0.50 | Flower allows 30–50% |
| 4 | Baseload volume B | B = s × V_P50 / H, in MW, fixed for the contract year. H = 8,760 or 8,784 | GBL Explained §1 |
| 5 | Strikes | Section 3 | |
| 6 | Annual return | r_y = PnL_y / (V_P50 × P_PPA,y). PnL = GBL legs + battery, in EUR | If P_PPA,y < 5 EUR/MWh, return is empty, `flag_low_ppa_price` = true, and the EUR figure is used |
| 7 | Battery | 25 MW / 100 MWh, standalone, profit-maximising across day-ahead arbitrage and ancillary services | Efficiency, cycle limits and reserve products: battery model note |
| 8 | Contract tenor | One year, struck again each year | Each contract year is one observation |
| 9 | Negative-price protection | PPA leg earns zero in slots with P_DA < 0 (strictly) | GBL Explained §3 |
| 10 | Imbalance | Left out | Open question to Flower (Q-F6) |
| 11 | GoOs | Left out | Valued separately in both legs, so the power PnL is unchanged |
| 12 | Benchmark | SE3 | Reported in every table, and every other zone is shown relative to it |
| 13 | Time and data rules | As `metric-dictionary-v1.md` section 0 (CET/CEST delivery days, 98% rule, hourly series for capture) | |

**PnL of one contract year** (GBL Explained §1, hourly, slots with valid price and wind):

  PnL_PPA,y = Σ_h 1[P_h ≥ 0] × W_h × (P_h − P_PPA,y)

  PnL_cPPA,y = Σ_h B × (P_cPPA,y − P_h)

  PnL_y = PnL_PPA,y + PnL_cPPA,y + PnL_BESS,y

## 3. Strike rule (was strike-rule-v0)

Both strikes are fair prices with **no risk premium**. The premium is a result (section 4.3), not an input.

**Past contract years** (2020 to the last complete year before the evaluation date E). Strike window = calendar year y − 1:

  P_cPPA,y = `price_mean_eur_mwh`(z, y − 1)

  P_PPA,y = `capture_rate_nonneg_wind_onshore_ratio`(z, y − 1) × P_cPPA,y

If year y − 1 fails the 98% rule for price or wind, year y gets no strike and `flag_strike_missing` = true. The year that contains E is left out. Sensitivity: a pooled 24-month window (years y − 2 and y − 1 together), compared with the base case on 2021–2025 only.

**Future contract years** (the year after E to the last listed Cal contract):

  P_cPPA,y = F(z, base, Cal-y, E), method `avg_2m` = mean daily settlement of that fixed contract over (E − 2 months, E]

  P_PPA,y = CR_nonneg of the last complete year before E × P_cPPA,y **[choice, open point Q-F7]**

E = last complete trading day before the run. `single_day` (settlement on E) is run as the check, and both are reported if a headline number moves by more than 10%. EEX first, Euronext only where EEX has no contract. Futures `DE` maps to spot `DE-LU` through `zones.csv`. Years beyond the curve get `flag_beyond_curve`. Columns of the forward table: `zone, product, delivery_period, price_eur_mwh, evaluation_date, method, settlement_days_used, settlement_days_expected, source, flag_thin`.

**Reporting rule.** Every forward-based number names its E. No table mixes two evaluation dates. Past-year results do not depend on E and are fixed after the lock.

**Known answers** (engine must reproduce, tolerance 1e-6, also in `tests/test_gate2_verdict.py`):

| Case (V = 100,000 MWh, strikes from P̄ = 50, CR = 0.85) | PnL_GBL at s = 30 / 40 / 50% | Return at 40% |
|---|---|---|
| Year y repeats year y − 1 | 0 / 0 / 0 | **0** |
| Prices +10% (P̄ = 55), CR unchanged | 275,000 / 225,000 / 175,000 € | **0.052941** |
| CR falls to 0.80, P̄ = 50 | −250,000 € at every share | **−0.058824** |

With unchanged volume, the GBL return of a zero-margin contract is:

  r_y = (CR_y / CR_y−1) × (1 + g_y) − 1 − s × g_y / CR_y−1,  with g_y = P̄_y / P̄_y−1 − 1

So the risk in the back-test comes from two things only: how much the yearly price moves (g) and how much the capture rate moves. Gate 2 indicator G2-02 is this formula.

## 4. Gate 4 definitions: EV, ES95 and implied risk premium

Gate 4 is computed on the **simulated** contract years built in Phase 2, not on the six back-test years. The back-test has six years per zone, and the worst 5% of six years is less than one year.

### 4.1 Expected value (EV)

  EV = (1 / N) × Σ_i r_i

over N simulated contract years of one zone. N ≥ 200 **[choice]**. Also reported in EUR: EV_EUR = mean of PnL_i. Report the GBL legs and the battery separately and together.

### 4.2 Expected shortfall at 95% (ES95)

Sort the N returns from worst to best. k = ceil(0.05 × N), which is 10 when N = 200.

  ES95 = (1 / k) × (sum of the k lowest r_i)

ES95 is a return, so it is negative when the tail loses money. "Higher is better" (−0.05 is better than −0.20). Also reported in EUR. No interpolation between ranks. Years flagged `flag_low_ppa_price` count only in the EUR version.

### 4.3 Implied risk premium (RP)

The margin m (EUR/MWh) added to P_cPPA in every simulated year that lifts ES95 to the loss limit −L:

  RP = smallest m ≥ 0 such that ES95(m) ≥ −L

A margin m adds s × V_P50 × m EUR to every year, so each return rises by s × m / P_PPA,i. P_PPA differs by year, so the tail can change order, and RP is solved numerically (bisection on m, tolerance 0.01 EUR/MWh). If ES95(0) ≥ −L already, RP = 0. Default **L = 0**, so the worst 5% of years break even on average **[choice, Q-F2]**. Two separate columns, as in the strike rule: `rp_implied_vs_trailing_spot_eur_mwh` (past-year strikes) and `rp_implied_vs_forward_eur_mwh` (forward strikes, with `evaluation_date` beside it).

**Known answer.** N = 200, r_i = (i − 100)/1000 for i = 0…199, P_PPA = 42.5 in every year, s = 0.40, L = 0:
k = 10, ES95 = **−0.0955**, EV = **−0.0005**, RP = 0.0955 × 42.5 / 0.40 = **10.146875 EUR/MWh**.

### 4.4 Gate 4 verdict, on the same scale as the other gates (proposal)

Same scores and tolerances as Gate 2 (`metric-dictionary-v1.md` section 4): ES95 gap to SE3 in points of return. ≥ −2 points scores 2, ≥ −5 points scores 1, below that scores 0. RP is reported beside it, not scored. **[choice]**, until Flower confirms the loss limit.

## 5. Change log

- v1, 30 Nov 2026: workshop decisions, onshore only, strike rule folded in, Gate 4 definitions added, return formula for the screen written out.
- v0, 22 Oct 2026: draft for the workshop (Wenhao Gu, review Devika).
