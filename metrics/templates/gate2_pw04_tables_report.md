# Gate 2 and Gate 4 tables under the PW04 rules (monthly, vs SE3, crisis switch)

From: Coding & Data · To: Methodology & Validation · Date: ${date}  
Rules: `docs/methods/gate2-gate4-rules-pw04-draft.md` (PW04-MV-01 draft), applied unchanged, including every **[choice]** value  
Data: ${n_zones} zones, every complete month ${first} to ${last}  
Code: `metrics/gate2_monthly.py` (MV's reference implementation; rule values read from `config/thresholds_pw04.csv`, unchanged) and `metrics/gate2_pw04_tables.py` (this layout). Run notes, checks and questions: section 8.

**Windows.** Recent = latest 12 complete months (**${rec_first} to ${rec_last}**, at least 9 valid). Historical = every complete month since ${first} (at least 48 valid). Benchmark SE3. Crisis switch: every result is shown with 2022 included and excluded.

## 1. Summary: Gate 2 verdict per country

Score = share of months **at least as good as SE3** (capture rate: margin ≥ −2%; spread: ≥ SE3). 2 if ≥ 60%, 1 if 40–60%, 0 below 40%, ND if too few valid months. PASS = capture rate scores 2 on both windows and the spread scores no 0; otherwise CONDITIONAL. Gate 2 has no FAIL.

${summary_table}

Italy is scored on ${italy_ref}, the zone with the most onshore wind energy over the record (${italy_ref_twh} TWh, next ${italy_next} at ${italy_next_twh} TWh; rules §1.6), chosen from the data on every run. Own CR trend = slope of the zone's own monthly capture rate (× 100), whole record, 2022 included; flag below ${trend_flag} points a year. It is reported, not scored.

Other Italian zones (2022 included):

${italy_table}

### What this run changed against the run to ${prev_last}

${change_table}

${change_summary}

## 2. Capture rate, onshore wind, all hours: monthly, recent window (${rec_first} to ${rec_last})

CR_m = (Σ G_h·P_h / Σ G_h) / mean(P_h) over the month's hours with both values. Empty (ND) if the month misses the 98% rule or |mean P| < 5 EUR/MWh. Margin vs SE3 = (CR_zone / CR_SE3 − 1) × 100.

${cr_table}

Margin against SE3, same month (%):

${margin_table}

## 3. Capture rate by year, over all the year's hours (reported, not scored)

Each value is computed over all the hours of the year with both a price and onshore wind, with the monthly rules applied to the year: at least 98% of the year's hours, and no value if |mean price| < 5 EUR/MWh. It is not the mean of the monthly values, so a year missing one month of data is ND here even when its other months have values. The Gate 2 score uses the months. File: `${yearly_file}`.

${hist_table}

${yearly_note}

## 4. Battery 4-hour spread: monthly, recent window (EUR/MWh)

Daily spread = mean of the 4 highest-priced hours minus mean of the 4 lowest, on the native step (16 highest minus 16 lowest quarter-hours since 1 Oct 2025). Monthly value = mean over the valid days, at least 90% of days. Margin vs SE3 uses the same formula as the capture rate; a month is at least as good when the zone's spread ≥ SE3's.

${spread_table}

**15-minute prices.** From 1 Oct 2025 the native spread uses quarter-hours, which raises it by about 5–10% over the hourly version (v1 hand-off §4b). ${qh_months} of the ${n_recent} recent months are quarter-hour months, so the spread comparison against older months is not like for like.

## 5. Full comparison table: zone × indicator × window × crisis setting

at least = share of months at least as good as SE3 (the scored measure); better = share of months with margin > 0 (Flower's measure); margins are the mean % margin in the better and worse months; trend = OLS slope of the monthly margin vs SE3 (historical only).

${full_table}

## 6. Gate 4

### 6.1 Futures liquidity (deal breaker)

Not recomputed here: `${liq_file}` (EEX Base; trade dates in its report). R = market volume / SE3 volume per product; score 2 if R ≥ 1, 1 if ≥ 0.5, 0 below. FAIL if Year and Quarter both score 0; PASS if all three score 2.

${liq_table}

Read with the caveats of the liquidity report: the Gate 4 verdict is the one against the SE3 reference set in `config/thresholds_pw04.csv` (`se3_reference`), the others are for comparison only, LT trades only on Euronext, and exchange volume leaves out OTC trading.

### 6.2 Back-test EV (reported, not scored), s = 40%

r_y = (CR_y / CR_y−1)·(1 + g_y) − 1 − s·g_y / CR_y−1, g_y = P_y / P_y−1 − 1. Contract year y is struck on year y−1 (non-negative-hours capture rate, the wind strike variant). EV = mean over contract years ${contract_years}. 2022 excluded removes contract years 2022 and 2023. The contract year that contains the evaluation date is left out (spec v1 §3).

${ev_table}

\* Fewer contract years than dictionary v1's minimum for the back-test (${min_in} with 2022 in; ${min_out} with it out, the same rule less the two crisis years). The PW04 draft reports EV without a minimum, so these values are shown, but they rest on very few years.

These EVs include contract year 2021 (${r2021_range} after prices rose) and leave out volume risk and the battery. They are not a profitability estimate.

## 7. Months with no capture rate

Reason: *price* = under 98% of hours with a price; *wind* = under 98% of hours with both price and onshore wind; *low P* = |mean P| < 5 EUR/MWh.

${nd_table}

## 8. Run notes

${notes}
