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
