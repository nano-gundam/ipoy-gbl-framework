# Gate 2 and Gate 4 rules for PW04: monthly comparison, crisis switch, futures liquidity

Task: PW04-MV-01 · From: Methodology & Validation · To: Coding & Data (Fernando Monárdez) · **Draft for the handoff on Tue 1 Dec 2026, 20:00**
Builds on: `metric-dictionary-v1.md`, `reference-portfolio-spec-v1.md`, Flower's feedback of 23 Nov
Reference code: `metrics/gate2_monthly.py`, `metrics/futures_liquidity.py` · Tests: `tests/test_gate2_monthly_and_liquidity.py` (21 pass)
Numbers: `data/processed/indicators/gate2_monthly_2025-12.csv`, `gate2_monthly_vs_se3_2025-12.csv`, `gate2_monthly_verdicts_2025-12.csv`, `futures_liquidity_2026-10-23.csv`

Coding's monthly tables were not on `main` by 30 Nov, so Methodology built the monthly numbers itself, from the checked 13-zone hourly data, to set the thresholds on real values. Coding can keep this code, rewrite it, or check theirs against it: the output should match to 1e-6. **[choice]** marks what can still change before the lock (now 7 Dec).

## What changes from dictionary v1

| v1 (PW03) | PW04 draft | Why |
|---|---|---|
| Capture rate averaged over 2023–2025 | Compared with SE3 **month by month** | Flower, 23 Nov: averages hide the trend |
| One score | **Recent and historical score** | Flower wants both |
| Non-negative-hours capture rate | **All-hours** capture rate for Gate 2. The non-negative variant stays for the wind strike | Matches the brief's definition and how dashboards show it |
| Worst back-test year (G2-02) in Gate 2 | Moved to Gate 4 as back-test EV, reported, not scored | Gate 4 holds the risk numbers |
| Gate 2 could FAIL (knock-out) | **Gate 2 has no deal breaker**: PASS or CONDITIONAL | Flower's three deal breakers sit in Gates 3, 4 and 5 |
| No crisis treatment | **Crisis switch** on every result | Flower, 23 Nov |
| Futures only a price input | **Futures liquidity test in Gate 4**, a deal breaker | Flower, 23 Nov |

## 1. Gate 2: monthly comparison with SE3

### 1.1 Monthly values per zone

One row per zone × calendar month, in CET/CEST (same delivery-day rule as dictionary 0.3).

- **Complete month.** Its last local day is in the data. Only complete months are used, including the complete months of 2026 once downloaded.
- **Valid month (completeness rule).** At least 98% of the month's expected hours have a price, rounded up: 730 of 744, 706 of 720, 659 of 672 (729 of 743 and 731 of 745 in the clock-change months). This is the yearly 98% rule applied to the month. The capture rate also needs 98% of hours with both price and onshore wind.
- **Capture rate, onshore wind, all hours:** CR_m = (Σ G_h P_h / Σ G_h) / (mean P_h), over the month's hours with both values. Empty if the month is not valid, or if |mean P| < 5 EUR/MWh (`flag_low_baseload`).
- **4-hour spread:** the mean of the daily 4-hour spreads (native step, dictionary v0 §5) over the valid days of the month. At least 90% of days must be valid **[choice]**.
- Also stored for context: price mean, negative-price time share, onshore wind energy, and the non-negative-hours capture rate.

### 1.2 Margin against SE3, same month

  margin_m(z) = (x_m(z) / x_m(SE3) − 1) × 100   (% better or worse than SE3 that month)

Same formula for capture rate and spread. No margin if either value is missing.

### 1.3 Windows

| Window | Months | Minimum valid months |
|---|---|---|
| **Recent** | The latest 12 complete months (today 2025-01 to 2025-12; moves forward as 2026 months are added) **[choice]** | 9 of 12 |
| **Historical** | Every complete month since 2019-01 | 48 |

### 1.4 What is reported, per zone × indicator × window × crisis setting

- **share_better**: share of months with margin > 0 (Flower's measure).
- **mean_margin_when_better_pct** and **mean_margin_when_worse_pct**.
- **share_at_least_as_good**: share of months with margin ≥ −tolerance. Tolerance = 2% for capture rate, 0 for spread **[choice]**.
- Historical window only: the **trend of the margin** (OLS slope, % per year), and the **zone's own capture-rate trend** (points of capture rate × 100 per year). The SE3 comparison cannot see a zone falling if SE3 falls faster, and today SE3 does.

### 1.5 Scores and verdict

The score uses share_at_least_as_good, not share_better. SE3 compared with itself has margin 0 every month, so share_better is 0% for SE3 by definition. The brief says SE3 must pass every gate, and if it fails, the rule is reviewed.

| Score | share_at_least_as_good |
|---|---|
| 2 (pass) | ≥ 60% **[choice]** |
| 1 (conditional) | 40–60% |
| 0 (fail) | < 40% |
| ND | fewer valid months than the window minimum |

**Gate 2 verdict**, computed separately with 2022 included and with it excluded:

- **PASS**: capture rate scores 2 on both recent and historical, and the spread scores no 0.
- **CONDITIONAL**: any capture-rate score of 1, 0 or ND, or a spread score of 0.
- **FAIL is not used.** Gate 2 has no deal breaker. A weak Gate 2 sends the country to Tier 2 with a condition. It does not knock it out.
- **Falling-trend flag**: own trend below −2 points per year **[choice]**. It is reported beside the verdict and does not change it, because SE3 itself carries the flag.

### 1.6 Zones

As in dictionary v1 §5. Single-zone countries are scored on their zone. **Italy gets one verdict from the zone with the most onshore wind energy** over the record. That is IT-SUD (65.6 TWh over 2019–2025, next IT-CSUD 28.1). All seven zones are listed beside it.

## 2. The crisis switch

One setting, `crisis_2022 ∈ {included, excluded}`. Every result table carries this column and shows both rows. Neither version is the headline. What "excluded" removes, gate by gate:

| Where | Removed when `excluded` |
|---|---|
| Gate 2 monthly comparison | The 12 calendar months of 2022, from both windows and from both trends. Today the recent window (2025) is unaffected |
| Gate 4 back-test (contract years) | **Contract year 2022** (delivered in 2022) **and contract year 2023** (struck on 2022 prices) |
| Gate 4 back-test, 24-month strike sensitivity | Also contract year 2024 (its strike window includes 2022) |
| Gate 4 simulation (Phase 2) | 2022 is left out of the sample the simulation is fitted on |
| Futures liquidity | Nothing. The window is the two months before the evaluation date (2026) |
| Strikes for future years | Nothing. They come from today's forward curve |

The year numbers (2019–2025) stay in the data. The switch only filters. With 2022 excluded, the back-test keeps 4 contract years (2020, 2021, 2024, 2025), or 3 where a year is missing.

## 3. Gate 4: futures liquidity (deal breaker)

### 3.1 Measure

L(z, p) = base-load volume traded (MWh) on all listed contracts of product type p ∈ {Month, Quarter, Year} for market z, over the strike window (E − 2 months, E]. Both exchanges (EEX, Euronext). Products are kept apart. A product that is listed but did not trade counts as 0. A market whose source does not publish volume is **ND, not 0**.

### 3.2 Score per product

R(z, p) = L(z, p) / L(SE3, p). Score 2 if R ≥ 1. Score 1 if 0.5 ≤ R < 1. Score 0 if R < 0.5 **[choice]**. ND if not measured.

### 3.3 Verdict (the deal breaker)

- **FAIL**: Year and Quarter both score 0. No usable exchange hedge for a one-year contract, so the market goes to the bottom of the list.
- **CONDITIONAL**: any product scores 1, 0 or ND.
- **PASS**: all three score 2. SE3 passes by construction.

### 3.4 Gate 4 in the Tier 1 screen

Scored: the liquidity verdict above. Reported, not scored: the back-test EV over the real contract years, with and without 2022 (spec v1 §3, s = 40%). ES95 and the implied risk premium need the simulation and belong to Tier 2.

## 4. First results (2019-01 to 2025-12; futures at E = 2026-10-23)

### Gate 2

| Country (zone) | CR recent: share better / mean margin | CR historical: share better, margin when better / worse | Own CR trend (pts/yr) | Spread recent / historical | Gate 2 (2022 in / out) |
|---|---|---|---|---|---|
| SE3 | benchmark | benchmark | **−3.4 (flag)** | 2 / 2 | PASS / PASS |
| NL | 100% / +18.9% | 82%, +19.9% / −4.4% | −1.3 | 2 / 2 | PASS / PASS |
| DE-LU | 92% / +17.0% | 61%, +21.0% / −8.4% | +0.1 | 2 / 2 | PASS / PASS |
| ES | 100% / +30.3% | 86%, +26.6% / −6.1% | −0.3 | 2 / 1 | PASS / PASS |
| IT (IT-SUD) | 100% / +28.8% | 90%, +27.8% / −2.8% | +0.2 | 1 / 2 | PASS / PASS |
| PL | 100% / +26.7% | 97%, +24.4% / −2.5% | −0.6 | 2 / 1 (2 without 2022) | PASS / PASS |
| LT | 67% / +10.7% | 77%, +19.1% / −2.6% | **−2.1 (flag)** | 2 / 2 | PASS / PASS |

Italy, other zones: all PASS except IT-NORD, which is CONDITIONAL because its recent spread is below SE3's in 9 of 12 months. It is not the reference zone.

**What the numbers say.**

1. **SE3 has the lowest capture rate in almost every month.** Its monthly range fell from 0.91–0.99 (2019) to 0.34–0.89 (2024). So every zone is at least as good as SE3 in most months, and capture rate does not separate the countries. Anchoring on SE3 makes the bar "no worse than the market where Flower already sells". By that bar, all six pass.
2. **The trend Flower asked for shows up only in each zone's own trend.** LT is falling at 2.1 points a year and SE3 at 3.4. Both are flagged. Relative to SE3, LT's margin is actually *rising* (+2.3%/yr), because SE3 falls faster.
3. **The crisis switch changes no verdict.** 2022 moves historical shares by up to 5 points (DE-LU 61% → 56%).
4. **Spain is not solved.** Our monthly 2025 values (all hours) range from 0.84 to 1.08, with 9 of 11 months above 0.90 (only January 0.88 and October 0.84 are below). Flower's dashboard shows every month below 0.90. Spain has no offshore wind, so the gap is not onshore vs offshore. It must come from a different profile, period or price. April 2025 is ND here: onshore wind data are missing for 36 hours on 28–29 April (the Iberian blackout), which breaks the 98% rule (question Q-F8).
5. **DE-LU sanity check holds**: PASS on both settings.

### Gate 4 liquidity (screen only, see caveats)

| Market | Month / Quarter / Year (MWh, 2 months) | Scores | Verdict |
|---|---|---|---|
| SE3 (EEX only) | 4,416 / 8,636 / 17,520 | 2 · 2 · 2 | PASS |
| NL | 2.4 m / 5.8 m / 17.3 m | 2 · 2 · 2 | PASS |
| DE-LU | 232 m / 287 m / 491 m | 2 · 2 · 2 | PASS |
| ES | 6.7 m / 9.2 m / 39.9 m | 2 · 2 · 2 | PASS |
| PL | 24,816 / 51,866 / 0 | 2 · 2 · 0 | CONDITIONAL |
| IT | not in the table | ND | CONDITIONAL |
| LT | Euronext, no volume published | ND | CONDITIONAL |

**Caveats before anyone reads these as liquidity verdicts.**

- **SE3's volume is badly undercounted.** Nordic zone hedging trades mostly on Euronext (system price futures + EPADs). The table counts EEX only, so the SE3 bar is tiny, and every EEX market beats it by orders of magnitude.
- **LT and IT are ND because of the data, not the market.** `metrics/forward_prices.py` sets Euronext volume to empty ("Euronext publishes no volume"). Yet the collector notes say traded volume and open interest on EPADs exist on Euronext. Italian futures (2,340 observations) are dropped because IT has no row in `zones.csv`.
- **Exchange volume is not total liquidity** (collector notes). OTC is invisible in both sources.
- A two-month window is one snapshot.

The rule can stay as written. The **inputs** must be fixed before the verdicts mean anything (Q-C2 to Q-C4).

### Gate 4 back-test EV (reported, s = 40%)

| | SE3 | NL | DE-LU | ES | IT-SUD | PL | LT |
|---|---|---|---|---|---|---|---|
| EV, 2022 included | 13.8% | 23.4% | 20.1% | 18.1% | 27.2% | 15.4% | 17.5% |
| EV, 2022 excluded | 21.6% | 31.8% | 25.5% | 27.0% | 32.3% | 20.2% | 20.6% |
| Contract years (in / out) | 6 / 4 | 6 / 4 | 6 / 4 | 6 / 4 | 6 / 4 | 5 / 3 | 6 / 4 |

These EVs include contract year 2021, which gained 50–170% when prices rose after the strike, and they leave out volume risk and the battery. They are not a profitability estimate. EV is positive mainly because prices drifted up over the period.

## 5. What Coding needs to build (by Mon 7 Dec)

1. The monthly table of §1.1 for the 13 zones, **with the complete months of 2026** (new download). Check it against `gate2_monthly_2025-12.csv` to 1e-6 on 2019–2025.
2. The comparison and verdict tables of §1.2–1.5, with the `crisis_2022` column. Rows: zone × indicator × window × crisis setting.
3. The crisis filter of §2 as one function used by every gate.
4. The liquidity table of §3, after fixing its inputs (Q-C2 to Q-C4).
5. Dashboard: monthly capture-rate lines per zone against SE3, with the 2022 band shaded and the switch as a toggle.

## 6. Questions

**To Coding & Data (Fernando)**

- **Q-C1.** Where are the monthly Gate 2 tables and futures volumes due today? If they exist, we check this draft against them before 20:00 tomorrow.
- **Q-C2.** Euronext volume: `forward_prices.py` says Euronext publishes none, while `power-futures-collector-operations.md` says EPAD volume and open interest exist there. Which is right? If the archive has them, please carry them into the table.
- **Q-C3.** For SE3, should liquidity count the system-price future, the SE3 EPAD, or the smaller of the two? A hedge needs both legs. Our default is the EPAD.
- **Q-C4.** Add IT to `zones.csv` for futures (PUN-based IT baseload), so Italy's liquidity is measured and not ND.
- **Q-C5.** Is `traded_volume_mwh` the sum over the 45 trading days of the window, or a single day? The draft assumes the sum.
- **Q-C6.** The 2026 download: which months are complete in ENTSO-E today, and does IT-CALA keep 2019–2020 as "zone did not exist" (ND), not as missing data?

**To Flower (via Company Liaison, Wed 2 Dec)**

- **Q-F8.** Your Spain dashboard: which wind profile (park, zone total, onshore only?), which price and which hours? Our zone-level onshore rate is above 0.90 in 9 of 11 valid months of 2025.
- **Q-F9.** SE3's own capture rate is falling faster than every screen country's. Is "no worse than SE3 month by month" still the bar? Or should there also be an absolute floor or trend limit (for example, a flag below −2 points a year)?
- **Q-F10.** Futures liquidity: which exchange volumes does Flower itself look at for SE3 (Euronext EPAD, system price, OTC)? The SE3 reference decides the whole test.
- **Q-F11.** Is "Year and Quarter both thin" the right deal breaker, or should any thin product fail?
- **Q-F12.** Recent = last 12 months: is that the horizon Flower means by "the next contract"?
