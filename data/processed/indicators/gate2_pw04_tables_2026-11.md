# Gate 2 and Gate 4 tables under the PW04 rules (monthly, vs SE3, crisis switch)

From: Coding & Data · To: Methodology & Validation · Date: 07 Dec 2026  
Rules: `docs/methods/gate2-gate4-rules-pw04-draft.md` (PW04-MV-01 draft), applied unchanged, including every **[choice]** value  
Data: 13 zones, every complete month 2019-01 to 2026-11  
Code: `metrics/gate2_monthly.py` (MV's reference implementation; rule values read from `config/thresholds_pw04.csv`, unchanged) and `metrics/gate2_pw04_tables.py` (this layout). Run notes, checks and questions: section 8.

**Windows.** Recent = latest 12 complete months (**2025-12 to 2026-11**, at least 9 valid). Historical = every complete month since 2019-01 (at least 48 valid). Benchmark SE3. Crisis switch: every result is shown with 2022 included and excluded.

## 1. Summary: Gate 2 verdict per country

Score = share of months **at least as good as SE3** (capture rate: margin ≥ −2%; spread: ≥ SE3). 2 if ≥ 60%, 1 if 40–60%, 0 below 40%, ND if too few valid months. PASS = capture rate scores 2 on both windows and the spread scores no 0; otherwise CONDITIONAL. Gate 2 has no FAIL.

| Country (zone) | CR recent: at least as good (score) · better, mean margin | CR historical, 2022 in | CR historical, 2022 out | Own CR trend (pts/yr) | Spread score recent / historical | Gate 2 (2022 in / out) |
|---|---|---|---|---|---|---|
| SE3 | benchmark | benchmark | benchmark | **-2.3 (flag)** | 2 / 2 | **PASS** / **PASS** |
| NL | 91% (2) · better 73%, +12.8% | 88% (2) · better 81% | 88% (2) | -1.0 | 2 / 2 | **PASS** / **PASS** |
| DE-LU | 73% (2) · better 64%, +13.0% | 67% (2) · better 61% | 63% (2) | +0.4 | 2 / 2 | **PASS** / **PASS** |
| ES | 92% (2) · better 83%, +25.0% | 88% (2) · better 85% | 87% (2) | +0.2 | 2 / 1 | **PASS** / **PASS** |
| PL | 92% (2) · better 83%, +19.7% | 96% (2) · better 95% | 96% (2) | -0.2 | 2 / 2 | **PASS** / **PASS** |
| LT | 83% (2) · better 67%, +8.4% | 88% (2) · better 77% | 87% (2) | -1.6 | 2 / 2 | **PASS** / **PASS** |
| IT (IT-SUD) | 100% (2) · better 100%, +22.5% | 96% (2) · better 92% | 95% (2) | +0.2 | 2 / 2 | **PASS** / **PASS** |

Italy is scored on IT-SUD, the zone with the most onshore wind energy over the record (75.2 TWh, next IT-CSUD at 32.2 TWh; rules §1.6), chosen from the data on every run. Own CR trend = slope of the zone's own monthly capture rate (× 100), whole record, 2022 included; flag below −2 points a year. It is reported, not scored.

Other Italian zones (2022 included):

| Zone | CR recent | CR historical | Spread recent | Spread historical | Gate 2 (2022 in / out) |
|---|---|---|---|---|---|
| IT-CSUD | 2 | 2 | 2 | 2 | **PASS** / **PASS** |
| IT-SICI | 2 | 2 | 2 | 2 | **PASS** / **PASS** |
| IT-SARD | 2 | 2 | 2 | 2 | **PASS** / **PASS** |
| IT-CALA | 2 | 2 | 2 | 2 | **PASS** / **PASS** |
| IT-CNOR | 2 | 2 | 2 | 2 | **PASS** / **PASS** |
| IT-NORD | 2 | 2 | 2 | 1 | **PASS** / **PASS** |

### What this run changed against the run to 2025-12

| Zone | Field | 2022 setting | To 2025-12 | To 2026-11 |
|---|---|---|---|---|
| IT-CALA | spread_4h_recent | excluded and included | 1 | 2 |
| IT-CNOR | spread_4h_recent | excluded and included | 1 | 2 |
| IT-CSUD | spread_4h_recent | excluded and included | 1 | 2 |
| IT-NORD | spread_4h_recent | excluded and included | 0 | 2 |
| IT-SARD | spread_4h_recent | excluded and included | 1 | 2 |
| IT-SICI | spread_4h_recent | excluded and included | 1 | 2 |
| IT-SUD | spread_4h_recent | excluded and included | 1 | 2 |
| PL | spread_4h_historical | included | 1 | 2 |
| IT-NORD | gate2_verdict | excluded and included | CONDITIONAL | PASS |
| SE3 | own CR trend (pts/yr) | included | -3.4 flag | -2.3 flag |
| LT | own CR trend (pts/yr) | included | -2.1 flag | -1.6 |

No capture-rate score changed. 2022 included: 13 PASS. 2022 excluded: 13 PASS. Months of the recent window with the spread at least as good as SE3, where that score changed: IT-CALA 9 of 12, IT-CNOR 8 of 12, IT-CSUD 8 of 12, IT-NORD 8 of 12, IT-SARD 9 of 12, IT-SICI 10 of 12, IT-SUD 9 of 12. Falling-trend flag: LT loses it.

## 2. Capture rate, onshore wind, all hours: monthly, recent window (2025-12 to 2026-11)

CR_m = (Σ G_h·P_h / Σ G_h) / mean(P_h) over the month's hours with both values. Empty (ND) if the month misses the 98% rule or |mean P| < 5 EUR/MWh. Margin vs SE3 = (CR_zone / CR_SE3 − 1) × 100.

| Zone | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 | 26-11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SE3 | 0.77 | 0.90 | 0.88 | 0.82 | 0.78 | 0.81 | 0.92 | 0.76 | 0.59 | 0.72 | 0.74 | 0.82 |
| NL | 0.92 | 0.89 | 0.91 | 0.81 | 0.90 | 1.00 | 0.83 | 0.86 | 0.93 | 0.83 | 0.79 | ND |
| DE-LU | 0.90 | 0.88 | 0.91 | 0.80 | 0.91 | 1.04 | 0.80 | 0.89 | 0.98 | 0.81 | 0.74 | ND |
| ES | 0.91 | 0.85 | 0.90 | 0.81 | 0.98 | 1.07 | 1.12 | 1.04 | 1.12 | 1.08 | 0.96 | 0.83 |
| PL | 0.93 | 0.83 | 0.96 | 0.98 | 1.02 | 1.04 | 0.93 | 0.95 | 0.98 | 0.91 | 0.90 | 0.80 |
| LT | 0.76 | 0.85 | 0.87 | 0.87 | 0.83 | 1.01 | 1.01 | 0.88 | 0.82 | 0.82 | 0.75 | 0.77 |
| IT-SUD | 0.96 | 0.93 | 0.95 | 0.91 | 1.03 | 0.96 | 0.95 | 0.95 | 0.99 | 0.98 | 0.96 | 0.92 |
| IT-CSUD | 0.97 | 0.97 | 1.00 | 0.99 | 1.02 | 0.96 | 0.94 | 0.96 | 1.01 | 0.98 | 1.02 | 0.96 |
| IT-SICI | 0.97 | 0.97 | 0.95 | 0.91 | 0.99 | 1.03 | 0.93 | 0.93 | 0.96 | 0.95 | 0.96 | 0.91 |
| IT-SARD | 0.99 | 1.00 | 0.99 | 0.94 | 1.04 | 0.87 | 0.83 | 0.96 | 0.99 | 0.99 | 0.91 | 0.88 |
| IT-CALA | 0.97 | 0.97 | 0.98 | 0.93 | 1.00 | 0.98 | 0.97 | 0.97 | 1.01 | 0.96 | 0.94 | 0.90 |
| IT-CNOR | 0.99 | 1.00 | 1.03 | 1.00 | 1.07 | 1.02 | 1.01 | 0.99 | 1.02 | 1.02 | 1.04 | 0.99 |
| IT-NORD | 1.01 | 0.98 | 1.00 | 1.01 | 1.07 | 1.02 | 1.00 | 1.01 | 1.01 | 1.01 | 1.02 | 1.00 |

Margin against SE3, same month (%):

| Zone | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 | 26-11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NL | +19 | -1 | +4 | -2 | +16 | +24 | -10 | +13 | +57 | +15 | +7 | ND |
| DE-LU | +16 | -3 | +4 | -2 | +17 | +29 | -13 | +17 | +66 | +12 | -0 | ND |
| ES | +18 | -6 | +3 | -2 | +26 | +33 | +22 | +36 | +89 | +50 | +29 | +2 |
| PL | +20 | -9 | +9 | +20 | +31 | +28 | +1 | +25 | +66 | +26 | +21 | -2 |
| LT | -1 | -6 | -1 | +6 | +7 | +25 | +10 | +15 | +39 | +14 | +0 | -6 |
| IT-SUD | +24 | +3 | +8 | +11 | +32 | +19 | +4 | +25 | +68 | +35 | +29 | +12 |
| IT-CSUD | +25 | +7 | +14 | +21 | +32 | +19 | +2 | +26 | +70 | +36 | +37 | +17 |
| IT-SICI | +26 | +7 | +9 | +11 | +27 | +27 | +1 | +22 | +62 | +32 | +28 | +11 |
| IT-SARD | +29 | +10 | +13 | +15 | +33 | +8 | -9 | +26 | +67 | +37 | +22 | +8 |
| IT-CALA | +26 | +7 | +11 | +14 | +28 | +21 | +6 | +27 | +71 | +33 | +26 | +10 |
| IT-CNOR | +28 | +10 | +17 | +22 | +38 | +25 | +10 | +30 | +72 | +41 | +40 | +20 |
| IT-NORD | +31 | +9 | +14 | +23 | +38 | +26 | +9 | +33 | +71 | +39 | +37 | +22 |

## 3. Capture rate by year, over all the year's hours (reported, not scored)

Each value is computed over all the hours of the year with both a price and onshore wind, with the monthly rules applied to the year: at least 98% of the year's hours, and no value if |mean price| < 5 EUR/MWh. It is not the mean of the monthly values, so a year missing one month of data is ND here even when its other months have values. The Gate 2 score uses the months. File: `gate2_yearly_2026-11.csv`.

| Zone | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (Jan–Nov) | Own trend (pts/yr) |
|---|---|---|---|---|---|---|---|---|---|
| SE3 | 0.966 | 0.801 | 0.880 | 0.690 | 0.809 | 0.832 | 0.761 | 0.824 | -2.3 |
| NL | 0.971 | 0.917 | 0.975 | 0.803 | 0.865 | 0.852 | 0.884 | 0.842 | -1.0 |
| DE-LU | 0.858 | 0.807 | 0.834 | 0.715 | 0.826 | 0.822 | 0.866 | 0.885 | +0.4 |
| ES | 0.957 | 0.954 | 0.927 | 0.958 | 0.875 | 0.880 | 0.965 | 0.926 | +0.2 |
| PL | ND | 0.935 | 0.951 | 0.837 | 0.872 | 0.875 | 0.943 | 0.946 | -0.2 |
| LT | 0.941 | 0.881 | 0.944 | 0.796 | 0.831 | 0.811 | 0.810 | 0.871 | -1.6 |
| IT-SUD | 0.955 | 0.926 | 1.005 | 0.927 | 0.962 | 0.934 | 0.950 | 0.946 | +0.2 |
| IT-CSUD | 0.973 | 0.923 | 1.007 | 0.916 | 0.987 | 0.944 | ND | 0.984 | +0.3 |
| IT-SICI | 0.878 | 0.921 | 0.979 | 0.909 | 0.956 | 0.929 | 0.975 | 0.906 | +0.6 |
| IT-SARD | 0.949 | 0.978 | 0.929 | 0.886 | 0.954 | ND | 0.949 | 0.927 | -0.2 |
| IT-CALA | ND | ND | 0.974 | 0.927 | 0.961 | 0.944 | 0.964 | 0.934 | -0.1 |
| IT-CNOR | 0.993 | 0.941 | 0.995 | 0.941 | 1.028 | 0.973 | 1.023 | 1.014 | +0.4 |
| IT-NORD | 0.983 | 0.953 | 1.054 | 0.919 | 1.028 | 0.982 | 1.024 | 1.023 | +0.3 |

2026 is a part year: January to November 2026, the complete months in the data. ND: PL 2019 (wind data on fewer than 98% of hours); IT-CSUD 2025 (wind data on fewer than 98% of hours); IT-SARD 2024 (wind data on fewer than 98% of hours); IT-CALA 2019 (price on 0% of hours); IT-CALA 2020 (price on 0% of hours).

## 4. Battery 4-hour spread: monthly, recent window (EUR/MWh)

Daily spread = mean of the 4 highest-priced hours minus mean of the 4 lowest, on the native step (16 highest minus 16 lowest quarter-hours since 1 Oct 2025). Monthly value = mean over the valid days, at least 90% of days. Margin vs SE3 uses the same formula as the capture rate; a month is at least as good when the zone's spread ≥ SE3's.

| Zone | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 | 26-11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SE3 | 44 | 67 | 72 | 66 | 76 | 80 | 82 | 63 | 75 | 98 | 89 | 129 |
| NL | 52 | 62 | 55 | 136 | 161 | 151 | 183 | 150 | 162 | 179 | 140 | 123 |
| DE-LU | 55 | 65 | 55 | 139 | 158 | 156 | 176 | 150 | 160 | 189 | 133 | 121 |
| ES | 51 | 54 | 61 | 82 | 88 | 112 | 118 | 135 | 181 | 201 | 190 | 142 |
| PL | 63 | 119 | 72 | 152 | 163 | 148 | 167 | 146 | 185 | 190 | 175 | 219 |
| LT | 97 | 149 | 146 | 135 | 94 | 109 | 141 | 127 | 123 | 145 | 124 | 160 |
| IT-SUD | 41 | 52 | 62 | 80 | 116 | 129 | 97 | 78 | 104 | 116 | 179 | 156 |
| IT-CSUD | 41 | 48 | 52 | 69 | 109 | 123 | 95 | 75 | 104 | 115 | 115 | 101 |
| IT-SICI | 40 | 52 | 73 | 103 | 116 | 130 | 92 | 103 | 162 | 218 | 191 | 170 |
| IT-SARD | 42 | 48 | 54 | 86 | 110 | 132 | 114 | 86 | 110 | 127 | 195 | 171 |
| IT-CALA | 40 | 52 | 62 | 80 | 116 | 129 | 92 | 78 | 103 | 131 | 183 | 163 |
| IT-CNOR | 41 | 47 | 45 | 68 | 101 | 108 | 86 | 75 | 104 | 109 | 100 | 99 |
| IT-NORD | 40 | 47 | 42 | 68 | 101 | 108 | 85 | 70 | 93 | 104 | 100 | 99 |

**15-minute prices.** From 1 Oct 2025 the native spread uses quarter-hours, which raises it by about 5–10% over the hourly version (v1 hand-off §4b). 12 of the 12 recent months are quarter-hour months, so the spread comparison against older months is not like for like.

## 5. Full comparison table: zone × indicator × window × crisis setting

at least = share of months at least as good as SE3 (the scored measure); better = share of months with margin > 0 (Flower's measure); margins are the mean % margin in the better and worse months; trend = OLS slope of the monthly margin vs SE3 (historical only).

| Zone | Indicator | Window | 2022 | Months | At least | Better | Margin better | Margin worse | Trend vs SE3 (%/yr) | Score |
|---|---|---|---|---|---|---|---|---|---|---|
| NL | capture_rate | recent | included | 11 | 91% | 73% | +19.2 | -4.3 |  | 2 |
| NL | capture_rate | recent | excluded | 11 | 91% | 73% | +19.2 | -4.3 |  | 2 |
| NL | capture_rate | historical | included | 94 | 88% | 81% | +19.9 | -4.4 | +2.2 | 2 |
| NL | capture_rate | historical | excluded | 82 | 88% | 79% | +18.4 | -3.9 | +2.4 | 2 |
| NL | spread_4h | recent | included | 12 | 75% | 75% | +92.9 | -11.6 |  | 2 |
| NL | spread_4h | recent | excluded | 12 | 75% | 75% | +92.9 | -11.6 |  | 2 |
| NL | spread_4h | historical | included | 95 | 85% | 85% | +89.9 | -19.4 | +8.4 | 2 |
| NL | spread_4h | historical | excluded | 83 | 88% | 88% | +96.9 | -21.4 | +7.7 | 2 |
| DE-LU | capture_rate | recent | included | 11 | 73% | 64% | +23.0 | -4.4 |  | 2 |
| DE-LU | capture_rate | recent | excluded | 11 | 73% | 64% | +23.0 | -4.4 |  | 2 |
| DE-LU | capture_rate | historical | included | 94 | 67% | 61% | +21.3 | -8.0 | +3.9 | 2 |
| DE-LU | capture_rate | historical | excluded | 82 | 63% | 56% | +21.5 | -7.6 | +4.0 | 2 |
| DE-LU | spread_4h | recent | included | 12 | 75% | 75% | +93.6 | -10.2 |  | 2 |
| DE-LU | spread_4h | recent | excluded | 12 | 75% | 75% | +93.6 | -10.2 |  | 2 |
| DE-LU | spread_4h | historical | included | 95 | 81% | 81% | +95.9 | -18.4 | +5.5 | 2 |
| DE-LU | spread_4h | historical | excluded | 83 | 84% | 84% | +103.5 | -18.9 | +4.6 | 2 |
| ES | capture_rate | recent | included | 12 | 92% | 83% | +30.7 | -3.6 |  | 2 |
| ES | capture_rate | recent | excluded | 12 | 92% | 83% | +30.7 | -3.6 |  | 2 |
| ES | capture_rate | historical | included | 94 | 88% | 85% | +27.3 | -5.8 | +4.0 | 2 |
| ES | capture_rate | historical | excluded | 82 | 87% | 83% | +26.2 | -5.8 | +4.1 | 2 |
| ES | spread_4h | recent | included | 12 | 83% | 83% | +62.0 | -16.6 |  | 2 |
| ES | spread_4h | recent | excluded | 12 | 83% | 83% | +62.0 | -16.6 |  | 2 |
| ES | spread_4h | historical | included | 95 | 49% | 49% | +71.4 | -31.2 | +10.8 | 1 |
| ES | spread_4h | historical | excluded | 83 | 55% | 55% | +72.9 | -26.3 | +10.1 | 1 |
| PL | capture_rate | recent | included | 12 | 92% | 83% | +24.7 | -5.2 |  | 2 |
| PL | capture_rate | recent | excluded | 12 | 92% | 83% | +24.7 | -5.2 |  | 2 |
| PL | capture_rate | historical | included | 83 | 96% | 95% | +24.5 | -3.9 | +1.8 | 2 |
| PL | capture_rate | historical | excluded | 71 | 96% | 94% | +24.2 | -3.9 | +1.9 | 2 |
| PL | spread_4h | recent | included | 12 | 100% | 100% | +90.7 | ND |  | 2 |
| PL | spread_4h | recent | excluded | 12 | 100% | 100% | +90.7 | ND |  | 2 |
| PL | spread_4h | historical | included | 95 | 60% | 60% | +114.7 | -29.7 | +18.5 | 2 |
| PL | spread_4h | historical | excluded | 83 | 67% | 67% | +115.6 | -28.0 | +17.6 | 2 |
| LT | capture_rate | recent | included | 12 | 83% | 67% | +14.5 | -3.7 |  | 2 |
| LT | capture_rate | recent | excluded | 12 | 83% | 67% | +14.5 | -3.7 |  | 2 |
| LT | capture_rate | historical | included | 94 | 88% | 77% | +18.6 | -2.9 | +1.3 | 2 |
| LT | capture_rate | historical | excluded | 82 | 87% | 74% | +16.8 | -3.0 | +1.4 | 2 |
| LT | spread_4h | recent | included | 12 | 100% | 100% | +71.4 | ND |  | 2 |
| LT | spread_4h | recent | excluded | 12 | 100% | 100% | +71.4 | ND |  | 2 |
| LT | spread_4h | historical | included | 95 | 95% | 95% | +115.9 | -3.2 | +6.1 | 2 |
| LT | spread_4h | historical | excluded | 83 | 99% | 99% | +123.9 | -10.6 | +4.9 | 2 |
| IT-SUD | capture_rate | recent | included | 12 | 100% | 100% | +22.5 | ND |  | 2 |
| IT-SUD | capture_rate | recent | excluded | 12 | 100% | 100% | +22.5 | ND |  | 2 |
| IT-SUD | capture_rate | historical | included | 95 | 96% | 92% | +27.1 | -2.8 | +3.9 | 2 |
| IT-SUD | capture_rate | historical | excluded | 83 | 95% | 90% | +25.8 | -2.8 | +4.0 | 2 |
| IT-SUD | spread_4h | recent | included | 12 | 75% | 75% | +39.2 | -14.4 |  | 2 |
| IT-SUD | spread_4h | recent | excluded | 12 | 75% | 75% | +39.2 | -14.4 |  | 2 |
| IT-SUD | spread_4h | historical | included | 95 | 68% | 68% | +77.8 | -23.4 | -6.7 | 2 |
| IT-SUD | spread_4h | historical | excluded | 83 | 72% | 72% | +82.3 | -21.1 | -7.5 | 2 |
| IT-CSUD | capture_rate | recent | included | 12 | 100% | 100% | +25.6 | ND |  | 2 |
| IT-CSUD | capture_rate | recent | excluded | 12 | 100% | 100% | +25.6 | ND |  | 2 |
| IT-CSUD | capture_rate | historical | included | 94 | 95% | 93% | +28.4 | -2.7 | +4.2 | 2 |
| IT-CSUD | capture_rate | historical | excluded | 82 | 94% | 91% | +27.0 | -2.7 | +4.3 | 2 |
| IT-CSUD | spread_4h | recent | included | 12 | 67% | 67% | +27.6 | -21.2 |  | 2 |
| IT-CSUD | spread_4h | recent | excluded | 12 | 67% | 67% | +27.6 | -21.2 |  | 2 |
| IT-CSUD | spread_4h | historical | included | 95 | 64% | 64% | +74.4 | -23.1 | -6.3 | 2 |
| IT-CSUD | spread_4h | historical | excluded | 83 | 67% | 67% | +79.0 | -21.0 | -7.1 | 2 |
| IT-SICI | capture_rate | recent | included | 12 | 100% | 100% | +21.9 | ND |  | 2 |
| IT-SICI | capture_rate | recent | excluded | 12 | 100% | 100% | +21.9 | ND |  | 2 |
| IT-SICI | capture_rate | historical | included | 95 | 91% | 87% | +28.1 | -6.6 | +4.4 | 2 |
| IT-SICI | capture_rate | historical | excluded | 83 | 89% | 86% | +26.8 | -6.6 | +4.5 | 2 |
| IT-SICI | spread_4h | recent | included | 12 | 83% | 83% | +63.1 | -16.2 |  | 2 |
| IT-SICI | spread_4h | recent | excluded | 12 | 83% | 83% | +63.1 | -16.2 |  | 2 |
| IT-SICI | spread_4h | historical | included | 95 | 76% | 76% | +154.7 | -21.3 | -38.1 | 2 |
| IT-SICI | spread_4h | historical | excluded | 83 | 82% | 82% | +161.6 | -20.3 | -39.9 | 2 |
| IT-SARD | capture_rate | recent | included | 12 | 92% | 92% | +24.4 | -9.1 |  | 2 |
| IT-SARD | capture_rate | recent | excluded | 12 | 92% | 92% | +24.4 | -9.1 |  | 2 |
| IT-SARD | capture_rate | historical | included | 94 | 91% | 88% | +26.7 | -4.3 | +3.4 | 2 |
| IT-SARD | capture_rate | historical | excluded | 82 | 90% | 87% | +25.8 | -4.3 | +3.5 | 2 |
| IT-SARD | spread_4h | recent | included | 12 | 75% | 75% | +48.9 | -19.9 |  | 2 |
| IT-SARD | spread_4h | recent | excluded | 12 | 75% | 75% | +48.9 | -19.9 |  | 2 |
| IT-SARD | spread_4h | historical | included | 95 | 72% | 72% | +87.5 | -19.2 | -3.7 | 2 |
| IT-SARD | spread_4h | historical | excluded | 83 | 76% | 76% | +91.7 | -18.4 | -4.6 | 2 |
| IT-CALA | capture_rate | recent | included | 12 | 100% | 100% | +23.4 | ND |  | 2 |
| IT-CALA | capture_rate | recent | excluded | 12 | 100% | 100% | +23.4 | ND |  | 2 |
| IT-CALA | capture_rate | historical | included | 71 | 100% | 100% | +30.0 | ND | +2.3 | 2 |
| IT-CALA | capture_rate | historical | excluded | 59 | 100% | 100% | +28.6 | ND | +3.5 | 2 |
| IT-CALA | spread_4h | recent | included | 12 | 75% | 75% | +41.2 | -14.9 |  | 2 |
| IT-CALA | spread_4h | recent | excluded | 12 | 75% | 75% | +41.2 | -14.9 |  | 2 |
| IT-CALA | spread_4h | historical | included | 71 | 63% | 63% | +61.6 | -22.7 | +8.6 | 2 |
| IT-CALA | spread_4h | historical | excluded | 59 | 69% | 69% | +64.9 | -20.0 | +5.0 | 2 |
| IT-CNOR | capture_rate | recent | included | 12 | 100% | 100% | +29.6 | ND |  | 2 |
| IT-CNOR | capture_rate | recent | excluded | 12 | 100% | 100% | +29.6 | ND |  | 2 |
| IT-CNOR | capture_rate | historical | included | 95 | 99% | 97% | +30.2 | -1.4 | +4.3 | 2 |
| IT-CNOR | capture_rate | historical | excluded | 83 | 99% | 96% | +29.0 | -1.4 | +4.4 | 2 |
| IT-CNOR | spread_4h | recent | included | 12 | 67% | 67% | +19.3 | -24.3 |  | 2 |
| IT-CNOR | spread_4h | recent | excluded | 12 | 67% | 67% | +19.3 | -24.3 |  | 2 |
| IT-CNOR | spread_4h | historical | included | 95 | 62% | 62% | +69.5 | -23.1 | -6.5 | 2 |
| IT-CNOR | spread_4h | historical | excluded | 83 | 65% | 65% | +73.9 | -21.1 | -7.2 | 2 |
| IT-NORD | capture_rate | recent | included | 12 | 100% | 100% | +29.2 | ND |  | 2 |
| IT-NORD | capture_rate | recent | excluded | 12 | 100% | 100% | +29.2 | ND |  | 2 |
| IT-NORD | capture_rate | historical | included | 95 | 100% | 98% | +30.6 | -1.4 | +4.2 | 2 |
| IT-NORD | capture_rate | historical | excluded | 83 | 100% | 98% | +29.3 | -1.4 | +4.4 | 2 |
| IT-NORD | spread_4h | recent | included | 12 | 67% | 67% | +15.9 | -25.6 |  | 2 |
| IT-NORD | spread_4h | recent | excluded | 12 | 67% | 67% | +15.9 | -25.6 |  | 2 |
| IT-NORD | spread_4h | historical | included | 95 | 55% | 55% | +60.8 | -21.8 | -7.1 | 1 |
| IT-NORD | spread_4h | historical | excluded | 83 | 58% | 58% | +63.9 | -20.5 | -7.7 | 1 |

## 6. Gate 4

### 6.1 Futures liquidity (deal breaker)

Not recomputed here: `futures_liquidity_verdicts_2026-11-27.csv` (EEX Base; trade dates in its report). R = market volume / SE3 volume per product; score 2 if R ≥ 1, 1 if ≥ 0.5, 0 below. FAIL if Year and Quarter both score 0; PASS if all three score 2.

| Market | SE3 reference | Ratio Month / Quarter / Year | Scores | Verdict |
|---|---|---|---|---|
| SE3 | SE3 | 1.00 / 1.00 / 1.00 | 2 · 2 · 2 | **PASS** |
| NL | SE3 | 445.18 / 403.02 / 57.04 | 2 · 2 · 2 | **PASS** |
| DE | SE3 | 32531.64 / 17969.80 / 1608.63 | 2 · 2 · 2 | **PASS** |
| ES | SE3 | 1096.13 / 775.96 / 117.57 | 2 · 2 · 2 | **PASS** |
| PL | SE3 | 3.50 / 2.57 / 0.02 | 2 · 2 · 0 | **CONDITIONAL** |
| LT | SE3 | ND / ND / ND | ND · ND · ND | **CONDITIONAL** |
| IT | SE3 | 3129.69 / 1717.17 / 151.59 | 2 · 2 · 2 | **PASS** |
| SE3 | NORDIC | 0.01 / 0.01 / 0.13 | 0 · 0 · 0 | **FAIL** |
| NL | NORDIC | 3.61 / 4.15 / 7.32 | 2 · 2 · 2 | **PASS** |
| DE | NORDIC | 264.06 / 184.84 / 206.49 | 2 · 2 · 2 | **PASS** |
| ES | NORDIC | 8.90 / 7.98 / 15.09 | 2 · 2 · 2 | **PASS** |
| PL | NORDIC | 0.03 / 0.03 / 0.00 | 0 · 0 · 0 | **FAIL** |
| LT | NORDIC | ND / ND / ND | ND · ND · ND | **CONDITIONAL** |
| IT | NORDIC | 25.40 / 17.66 / 19.46 | 2 · 2 · 2 | **PASS** |

Read with the caveats of the liquidity report: the SE3 reference is still open (zonal EPAD on EEX vs Nordic system contract, Q-C3), LT trades only on Euronext in lots (ND until converted), and exchange volume leaves out OTC trading.

### 6.2 Back-test EV (reported, not scored), s = 40%

r_y = (CR_y / CR_y−1)·(1 + g_y) − 1 − s·g_y / CR_y−1, g_y = P_y / P_y−1 − 1. Contract year y is struck on year y−1 (non-negative-hours capture rate, the wind strike variant). EV = mean over contract years 2020–2025. 2022 excluded removes contract years 2022 and 2023. The contract year that contains the evaluation date is left out (spec v1 §3).

| Zone | EV, 2022 in | EV, 2022 out | Worst year, 2022 in | Worst year, 2022 out | Contract years (in / out) |
|---|---|---|---|---|---|
| SE3 | 13.8% | 21.6% | -35.6% | -35.6% | 6 / 4 |
| NL | 23.4% | 31.8% | -25.5% | -15.1% | 6 / 4 |
| DE-LU | 20.1% | 25.5% | -18.3% | -13.3% | 6 / 4 |
| ES | 18.1% | 27.0% | -32.5% | -17.0% | 6 / 4 |
| PL | 15.4% | 20.2% | -13.5% | -5.4% | 5 / 3 |
| LT | 17.5% | 20.6% | -26.7% | -19.7% | 6 / 4 |
| IT-SUD | 27.2% | 32.3% | -31.3% | -15.9% | 6 / 4 |
| IT-CSUD | 30.8% | 40.5% | -29.2% | -18.2% | 5 / 3 |
| IT-SICI | 22.7% | 26.6% | -29.8% | -10.8% | 6 / 4 |
| IT-SARD | 34.2%\* | 50.2%\* | -28.0% | -12.1% | 4 / 2 |
| IT-CALA | 8.8%\* | -1.8%\* | -31.2% | -8.9% | 4 / 2 |
| IT-CNOR | 28.0% | 31.0% | -29.6% | -19.3% | 6 / 4 |
| IT-NORD | 29.7% | 36.8% | -28.1% | -17.8% | 6 / 4 |

\* Fewer contract years than dictionary v1's minimum for the back-test (5 of 6 with 2022 in; 3 of 4 with it out, the same rule less the two crisis years). The PW04 draft reports EV without a minimum, so these values are shown, but they rest on very few years.

These EVs include contract year 2021 (+53% to +169% after prices rose) and leave out volume risk and the battery. They are not a profitability estimate.

## 7. Months with no capture rate

Reason: *price* = under 98% of hours with a price; *wind* = under 98% of hours with both price and onshore wind; *low P* = |mean P| < 5 EUR/MWh.

| Zone | Year | Reason | Months | Which |
|---|---|---|---|---|
| DE-LU | 2026 | price | 1 | 11 |
| ES | 2025 | wind | 1 | 04 |
| IT-CALA | 2019 | price | 12 | 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12 |
| IT-CALA | 2020 | price | 12 | 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12 |
| IT-CSUD | 2025 | wind | 1 | 10 |
| IT-SARD | 2024 | wind | 1 | 07 |
| LT | 2019 | wind | 1 | 08 |
| NL | 2026 | price | 1 | 11 |
| PL | 2019 | wind | 12 | 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12 |

## 8. Run notes

> This file replaces the v1 tables of 15 Nov (yearly averages, non-negative-hours capture rate, G2-02 in Gate 2, knock-out). Those rules are superseded by the PW04 draft. The v1 numbers stay in `gate2_verdicts_2026-11-15.csv` and `gate2_country_verdicts_2026-11-15.csv`.

**Data.** 2026 raw data from branch `data/2026-entsoe-raw`, raw file download 1 Dec 2026. Futures liquidity from `futures_liquidity_verdicts_2026-11-27.csv` (trade dates 2026-08-06 to 2026-11-27).

**Checks.**

- The screen dataset was rebuilt with 2026 added (`harmonise.build_screen`, years 2019-2026). Its 2019-2025 part is identical to the locked `data/processed/entsoe/` files, all 13 zones, hourly and native prices.
- The monthly table matches MV's `gate2_monthly_2025-12.csv` on 2019-2025 to 1e-6 in every column.
- The comparison and verdict tables were recomputed from the monthly table with `metrics.gate2_monthly.compare` and `verdicts` on `main`: every share, margin, trend, score and verdict matches.
- The locked 2019-2025 data are unchanged. The three download gaps (IT-CSUD Oct 2025, IT-SARD Jul 2024, PL 2019 wind) were **not** re-downloaded: that waits for MV's go-ahead.

**Data behind the NDs (section 7).**

- **NL and DE-LU, November 2026**: day-ahead prices for 21 Nov are missing in the raw download (97% of hours, below 98%). Their recent window has 11 of 12 months, still above the minimum of 9. A re-download should close it.
- **LT August 2019**: onshore wind below 98% of hours in that month (already in MV's run).
- **IT-CALA 2019–2020**: the zone did not exist (created 1 Jan 2021). Expected, not a gap.
- **IT-CSUD Oct 2025, IT-SARD Jul 2024, PL 2019, ES Apr 2025**: as in the v1 hand-off. The first three are download gaps (ENTSO-E has the data); ES April is the 28 Apr blackout. Under the monthly rules each costs only its months, so no zone is ND any more.

**Questions for MV.**

- **Q-C7.** Re-download the four gaps (NL and DE-LU 21 Nov 2026 prices, IT-CSUD Oct 2025, IT-SARD Jul 2024, PL 2019 wind)? Only the 2019–2025 ones touch the data lock.
- **Q-C8.** The recent window now runs Dec 2025 to Nov 2026 and moves every month. Fix it at the data-lock month for the 11 Dec visit, or let it move?
- **Q-C9.** With 2026 in, every zone passes Gate 2 on both settings. Is that the intended outcome of "no worse than SE3" (see Q-F9), or should an absolute floor be added?
- **Q-C10.** IT-CALA's and IT-SARD's back-test EV rests on 4 contract years with 2022 in and 2 with it out (marked \* in 6.2), and IT-CALA's EV turns negative only in the 2-year version. Should the reported EV be ND below a minimum, as G2-02 was in dictionary v1?
