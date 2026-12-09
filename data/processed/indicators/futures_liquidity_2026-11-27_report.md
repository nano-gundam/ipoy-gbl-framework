# Futures liquidity for Gate 4 (PW04-CD-01, Part B)

Built on 2026-12-09 22:39 UTC from `power_futures.sqlite` (table version futures-liquidity-0.2).
EEX trade dates: 2026-08-06 to 2026-11-27, 82 days.

Files:

- `futures_liquidity_2026-11-27.csv`: EEX Base, in MWh, with the ratios to SE3
- `futures_liquidity_peak_2026-11-27.csv`: EEX Peak and PeakMo-Su, in MWh
- `futures_liquidity_euronext_lots_2026-11-27.csv`: Euronext, in lots, with the total volume also in MWh
- `futures_liquidity_coverage_2026-11-27.csv`: coverage and the screen-market to futures-area map
- `futures_liquidity_verdicts_2026-11-27.csv`: Gate 4 liquidity scores and verdicts (PW04-MV-01 draft rule)
- `futures_liquidity_common_dates_2026-11-27.csv`: Base volume per market and exchange over the trade dates both
  exchanges have, so EEX and Euronext totals cover the same days. `max_trades` is the lots
  traded: each trade is at least one lot, so there were at most this many trades. Neither
  exchange publishes trade counts for free.

**What this is.** Exchange-cleared futures volume per market, compared with SE3. Flower named
thin futures trading a deal breaker on 23 Nov 2026, so Gate 4 compares each screen market's
futures liquidity with SE3's, which is already thin. These tables are the numbers that rule will
read. The rule itself, and whether the test is scored in Tier 1, are Methodology's to decide.
No futures price here is used for any forecast.

## Headline: Base, whole window, Month / Quarter / Year

| area               | days traded        | avg MWh/day                        | ÷ SE3 zonal             | ÷ Nordic                |
| ------------------ | ------------------ | ---------------------------------- | ----------------------- | ----------------------- |
| DE                 | 100% / 100% / 100% | 8,369,757 / 8,152,811 / 10,835,922 | 32,532 / 17,970 / 1,609 | 264 / 185 / 206         |
| IT                 | 100% / 100% / 100% | 805,209 / 779,074 / 1,021,105      | 3,130 / 1,717 / 152     | 25 / 18 / 19            |
| ES                 | 100% / 100% / 100% | 282,013 / 352,049 / 791,949        | 1,096 / 776 / 118       | 8.9 / 7.98 / 15         |
| NL                 | 100% / 100% / 100% | 114,536 / 182,850 / 384,206        | 445 / 403 / 57          | 3.61 / 4.15 / 7.32      |
| NORDIC (reference) | 100% / 99% / 95%   | 31,696 / 44,107 / 52,476           | 123 / 97 / 7.79         | 1 / 1 / 1               |
| SE3                | 17% / 9% / 4%      | 257 / 454 / 6,736                  | 1 / 1 / 1               | 0.0081 / 0.0103 / 0.128 |
| PL                 | 26% / 18% / 1%     | 901 / 1,167 / 107                  | 3.5 / 2.57 / 0.0159     | 0.0284 / 0.0265 / 0.002 |

*days traded*: share of trade dates with any volume. *avg MWh/day*: over every trade date.
*÷ SE3 zonal*, *÷ Nordic*: the market's volume over SE3's on the same trade dates.

## Gate 4 liquidity verdict (PW04-MV-01 draft rule §3)

| futures_area | reference       | volume_source | ratio_month | ratio_quarter | ratio_year | score_month | score_quarter | score_year | gate4_liquidity_verdict | reason                                                                                                                                                                                                                |
| ------------ | --------------- | ------------- | ----------- | ------------- | ---------- | ----------- | ------------- | ---------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SE3          | SE3             | EEX           | 1.0         | 1.0           | 1.0        | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of SE3 zonal                                                                                                                                                        |
| NL           | SE3             | EEX           | 445.179     | 403.024       | 57.037     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of SE3 zonal                                                                                                                                                        |
| DE           | SE3             | EEX           | 32531.643   | 17969.8       | 1608.635   | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of SE3 zonal                                                                                                                                                        |
| ES           | SE3             | EEX           | 1096.132    | 775.959       | 117.568    | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of SE3 zonal                                                                                                                                                        |
| PL           | SE3             | EEX           | 3.501       | 2.572         | 0.016      | 2           | 2             | 0          | CONDITIONAL             | Year scores 0: volume 2% of SE3 zonal, needs 50% for 1                                                                                                                                                                |
| LT           | SE3             | EURONEXT      | 0.822       | 2.341         | 0.0        | 1           | 2             | 0          | CONDITIONAL             | Month scores 1: volume 82% of SE3 zonal, needs 100% for 2; Year scores 0: volume 0% of SE3 zonal, needs 50% for 1                                                                                                     |
| IT           | SE3             | EEX           | 3129.693    | 1717.175      | 151.587    | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of SE3 zonal                                                                                                                                                        |
| SE3          | NORDIC          | EEX           | 0.008       | 0.01          | 0.128      | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 13% of Nordic system, Quarter 1%, needs 50%                                                                                                                                |
| NL           | NORDIC          | EEX           | 3.614       | 4.146         | 7.322      | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Nordic system                                                                                                                                                    |
| DE           | NORDIC          | EEX           | 264.06      | 184.84        | 206.493    | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Nordic system                                                                                                                                                    |
| ES           | NORDIC          | EEX           | 8.897       | 7.982         | 15.092     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Nordic system                                                                                                                                                    |
| PL           | NORDIC          | EEX           | 0.028       | 0.026         | 0.002      | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume under 1% of Nordic system, Quarter 3%, needs 50%                                                                                                                           |
| LT           | NORDIC          | EURONEXT      | 0.005       | 0.007         | 0.0        | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 0% of Nordic system, Quarter 1%, needs 50%                                                                                                                                 |
| IT           | NORDIC          | EEX           | 25.404      | 17.663        | 19.458     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Nordic system                                                                                                                                                    |
| SE3          | EURONEXT_SE3    | EURONEXT      | 1.0         | 1.0           | 1.0        | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext SE3 EPAD                                                                                                                                                |
| NL           | EURONEXT_SE3    | EEX           | 9.967       | 6.689         | 4.484      | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext SE3 EPAD                                                                                                                                                |
| DE           | EURONEXT_SE3    | EEX           | 805.127     | 308.572       | 111.42     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext SE3 EPAD                                                                                                                                                |
| ES           | EURONEXT_SE3    | EEX           | 25.219      | 15.199        | 9.538      | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext SE3 EPAD                                                                                                                                                |
| PL           | EURONEXT_SE3    | EEX           | 0.096       | 0.047         | 0.0        | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 0% of Euronext SE3 EPAD, Quarter 5%, needs 50%                                                                                                                             |
| LT           | EURONEXT_SE3    | EURONEXT      | 0.018       | 0.013         | 0.0        | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 0% of Euronext SE3 EPAD, Quarter 1%, needs 50%                                                                                                                             |
| IT           | EURONEXT_SE3    | EEX           | 77.201      | 26.946        | 10.741     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext SE3 EPAD                                                                                                                                                |
| SE3          | EURONEXT_NORDIC | EURONEXT      | 0.042       | 0.045         | 0.116      | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 12% of Euronext Nordic system, Quarter 5%, needs 50%                                                                                                                       |
| NL           | EURONEXT_NORDIC | EEX           | 0.418       | 0.304         | 0.519      | 0           | 0             | 1          | CONDITIONAL             | Month scores 0: volume 42% of Euronext Nordic system, needs 50% for 1; Quarter scores 0: volume 30% of Euronext Nordic system, needs 50% for 1; Year scores 1: volume 52% of Euronext Nordic system, needs 100% for 2 |
| DE           | EURONEXT_NORDIC | EEX           | 33.747      | 14.018        | 12.896     | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext Nordic system                                                                                                                                           |
| ES           | EURONEXT_NORDIC | EEX           | 1.057       | 0.69          | 1.104      | 2           | 1             | 2          | CONDITIONAL             | Quarter scores 1: volume 69% of Euronext Nordic system, needs 100% for 2                                                                                                                                              |
| PL           | EURONEXT_NORDIC | EEX           | 0.004       | 0.002         | 0.0        | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 0% of Euronext Nordic system, Quarter under 1%, needs 50%                                                                                                                  |
| LT           | EURONEXT_NORDIC | EURONEXT      | 0.001       | 0.001         | 0.0        | 0           | 0             | 0          | FAIL                    | Year and Quarter both score 0: Year volume 0% of Euronext Nordic system, Quarter under 1%, needs 50%                                                                                                                  |
| IT           | EURONEXT_NORDIC | EEX           | 3.236       | 1.224         | 1.243      | 2           | 2             | 2          | PASS                    | Month, Quarter and Year volumes all at least 100% of Euronext Nordic system                                                                                                                                           |

Each product's whole-window ratio to the reference scores 2 (≥ 1), 1 (≥ 0.5) or 0 (below).
**FAIL** if Year and Quarter both score 0, **PASS** if all three score 2, otherwise
**CONDITIONAL**. The rule is applied once against each of four SE3 references, never combined,
until the reference is chosen (question 1): `SE3` (EEX SE3 zonal), `NORDIC` (EEX Nordic system),
`EURONEXT_SE3` (Euronext SE3 EPAD) and `EURONEXT_NORDIC` (Euronext Nordic system).

- **One exchange per ratio.** A market's volume comes from the reference's exchange when the
  market trades there, otherwise from the exchange that lists it (`volume_source`). Volumes of
  the two exchanges are never added.
- **Same trade dates.** Each ratio reads only the trade dates both sides have. Against a Euronext
  reference, EEX volumes count only on dates with a final Euronext reading.
- **Euronext in MWh.** Lots × 1 MW × hours in the delivery period (CET/CEST, so a month
  with the March clock change has one hour less). The lot size is `euronext_lot_mw` in
  `config/thresholds_pw04.csv` (question 5).
- A product the area does not list counts as 0; an area with no futures is ND, never FAIL.
  The draft rule reads a two-month window; this table reads the whole archive window (question 2).

## Euronext, in lots: Base, whole window, Day / Week / Month / Quarter / Year

Trade dates 2026-09-18 to 2026-11-27 (46 with a final reading). LT trades only here.

| area               | days traded                    | avg lots/day                | avg open interest (lots)         |
| ------------------ | ------------------------------ | --------------------------- | -------------------------------- |
| NORDIC (reference) | 15% / 22% / 100% / 100% / 100% | 2.8 / 3.7 / 378 / 262 / 103 | 18 / 34 / 15,428 / 7,325 / 9,252 |
| SE3                | – / – / 61% / 54% / 76%        | – / – / 16 / 12 / 12        | – / – / 4,621 / 645 / 2,598      |
| LT                 | – / – / 22% / 13% / 0%         | – / – / 0.3 / 0.2 / 0       | – / – / 16 / 6.5 / 6.9           |

The CSV also gives `total_mwh`, the lots converted to MWh as in the verdicts. The Nordic row is
the system contract; the SE3 and LT rows are their EPAD contracts. `–`: not listed.

## Read this before using the numbers

- **No yearly history.** The archive starts on 2026-08-06. "Per year" means 2026 to date, about
  four months. Each calendar month is reported, plus the whole window.
- **Exchange-cleared volume is not total liquidity.** Much hedging is bilateral (OTC) and shows
  in neither exchange. A low number can mean bilateral trading, not an illiquid market.
- **SE3 zonal is very thin.** Most monthly ratios to it are empty because SE3 did not trade, and
  the rest swing widely. Use the `window` rows for comparisons.
- **Null is not zero.** EEX reports a contract that did not trade with no volume at all, never
  with a zero. Totals read that as no trade; `volume_null_rows` counts those rows.
- **Italy is one futures market.** EEX `IT` serves all seven Italian zones; it appears once.
- **Venues are never added.** SE3 and the Nordic system also trade on Euronext. Those volumes
  are kept apart from EEX: each ratio reads one exchange only.
- **The collector's run log starts 2026-09-19.** Earlier trade dates were backfilled in one run,
  so a partial collection before then could not be detected. Euronext snapshots not yet loaded
  into the archive have no run log; their coverage is judged from the readings alone.

## Coverage

Screen market to futures area:

| futures_area | zone                                                         |
| ------------ | ------------------------------------------------------------ |
| SE3          | SE3                                                          |
| NL           | NL                                                           |
| DE           | DE-LU                                                        |
| ES           | ES                                                           |
| PL           | PL                                                           |
| LT           | LT                                                           |
| IT           | IT-NORD, IT-CNOR, IT-CSUD, IT-SUD, IT-CALA, IT-SICI, IT-SARD |
| NORDIC       | NORDIC                                                       |

- Markets read from Euronext only (lots table and verdicts): LT.
- Markets with no futures in any source: none.
- Trade dates missing for a market: LT (5: 2026-09-23, 2026-09-24, 2026-09-29, 2026-09-30, 2026-10-01).
- Collector runs that did not end `ok` and were not re-collected: none.

## How this was built

```
gh release download eex-db --pattern power_futures.sqlite --repo nano-gundam/ipoy-euronext-collector --dir ~/data/ipoy
git clone --filter=blob:none --sparse https://github.com/nano-gundam/ipoy-euronext-collector ~/data/ipoy/ipoy-euronext-collector
git -C ~/data/ipoy/ipoy-euronext-collector sparse-checkout set data/raw
python -m metrics.futures_liquidity --archive ~/data/ipoy/power_futures.sqlite \
    --euronext-dir ~/data/ipoy/ipoy-euronext-collector/data/raw
```

The archive is the collector's official database (`eex-db` release, refreshed daily). Euronext
readings come from the archive (loaded up to 2026-10-12) and from the raw two-hourly snapshots
the collector commits after that. Both stay outside this repository: EEX terms allow private
use, not republication of the raw rows, so only these derived tables are committed. Files are
named by the archive's last EEX trade date; Euronext readings after it are left out so every
table covers the same window.

Decisions taken for this delivery, open to revision by Methodology:

- **Period:** each calendar month of trade dates, plus the whole window.
- **Two daily averages:** over every trade date of the period, and over the trade dates with
  any volume, with the share of trade dates with volume beside them.
- **SE3 twice in the main table, never summed:** the EEX SE3 zonal contract and the EEX Nordic
  system contract. Each market gets a ratio to both, over the trade dates both have. A ratio is
  left empty when SE3 traded nothing in the period. The verdicts add the two Euronext references.
- **Products:** Base in the main table; Peak and PeakMo-Su in a second table without ratios.
  Month, Quarter and Year are separate rows (`maturity_type`), never mixed.
- **Two views:** all contracts each area lists, and only the delivery periods every area lists
  on that trade date, so curve length does not drive the comparison.
- **Open interest** is a stock, not a flow: its daily total is averaged over the period and
  given for the last trade date, with no ratio.
- **One row per futures area.** The screen-market to futures-area map is in the coverage
  table. DE-LU reads the DE futures (the `DE` alias in `harmonise/zones.csv`); the seven
  Italian zones read the one EEX `IT` area. This map is a working version.
- **Null as no trade:** totals read a null EEX volume as no trade; null and zero rows are
  counted in every row.
- **Contract-count dips** (working rule): a trade date where an area lists fewer contracts than
  on both neighbouring trade dates is flagged in the coverage table. The contract universe
  rolls over time, so completeness is judged against neighbouring days, not the whole archive.
- **Euronext final readings:** a reading stamped before 15:00 CET may still hold the previous
  session's values and is dropped (the forward-price table's cutoff). A contract read several
  times after the cutoff keeps the latest stamp, since volume still grows after 15:00
  (working rule). Expected trade dates are the EEX trade dates, so a day with no final
  Euronext reading shows as missing.
- **Euronext units:** the lots table stays in lots, with `total_mwh` beside it; the verdicts
  read MWh (question 5).

## Questions for Flower and Methodology

1. **Which volume counts as SE3's liquidity?** The EEX SE3 zonal contract, the EEX Nordic system
   contract, the Euronext SE3 EPAD or the Euronext Nordic system contract. All four are scored;
   none is chosen.
   The venue matters: the Euronext SE3 EPAD traded on 61% / 54% / 76% of trade dates
   (Month / Quarter / Year, from 2026-09-18), the EEX SE3 zonal contract on 17% / 9% / 4%
   (from 2026-08-06). On EEX alone, SE3 looks thinner than it is. *(Methodology and Flower)*
2. **Is a window of a few months of 2026 enough for a Gate 4 deal-breaker test,** or is the test provisional
   until more history builds up? And which daily average should the rule read: over every trade
   date, or over the days with a trade? *(Methodology and Flower)*
3. **How is the OTC share handled:** a caveat only, or an adjustment from a published source?
4. **SE3 zonal is too thin to be a stable yardstick.** Most monthly ratios to it are empty and the
   rest swing widely. Should the rule read the whole-window ratio only, or use the Nordic system
   contract as the yardstick?
5. **Euronext lots to MWh.** Euronext publishes volume and open interest in lots. The working
   lot size is 1 MW per delivery hour, from the Euronext specification of 29 Aug 2025.
   Is that still the current specification?
6. **All listed contracts or common delivery periods?** DE lists 28 months ahead, SE3 and PL 10.
   Both views are given.
7. **Does one Italian futures market score the same for all seven Italian zones?**
8. **Should open interest feed the test** beside traded volume, or stay as context?
9. **Base only?** Peak is reported separately and not compared with SE3, which has no Peak
   contract. Does the test read Base alone?
10. **A null EEX volume is read as no trade.** EEX never writes a zero, so the two cannot be told
    apart in the data. Is that reading acceptable?
11. **Does EEX traded volume include OTC trades registered for clearing?** DE averages about
    27 TWh a day across Month, Quarter and Year, which looks large for on-exchange trading
    alone. If it does, the OTC caveat above covers only bilateral trades that are never
    cleared. *(Flower)*

## Columns

| Column                                                            | Meaning                                                                                                        |
| ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `futures_area`, `source`, `role`                                  | Exchange area (`DE`, `IT`, `NORDIC`, ...), exchange, `screen` or `reference` (Nordic system)                   |
| `product`, `maturity_type`                                        | Base / Peak / PeakMo-Su; Month, Quarter or Year contracts, never mixed                                         |
| `view`                                                            | `all_listed`: every contract the area lists. `common_periods`: only delivery periods every area lists that day |
| `period`, `period_first_date`, `period_last_date`                 | Calendar month of trade dates (`2026-09`) or `window` (all of them)                                            |
| `trade_dates`, `days_traded`, `share_days_traded`                 | Exchange trade dates in the period; those with any volume; their share                                         |
| `total_mwh`                                                       | Exchange-cleared volume over the period                                                                        |
| `avg_daily_mwh_all_days`                                          | `total_mwh` / `trade_dates`: days without a trade count as zero                                                |
| `avg_daily_mwh_traded_days`                                       | `total_mwh` / `days_traded`: how much trades on a day when anything trades                                     |
| `ratio_to_se3_zonal`, `ratio_to_nordic_system`                    | Volume / SE3's volume on the same trade dates. Empty when SE3 traded nothing. Main table only                  |
| `contracts_listed`                                                | Delivery periods the area listed during the period                                                             |
| `rows`, `volume_null_rows`, `volume_zero_rows`                    | Contract-day rows; those with no volume reported; those reported as zero                                       |
| `avg_open_interest_mwh`, `last_open_interest_mwh`, `oi_null_rows` | Open positions: daily total averaged over the period, the total on its last trade date, rows without a value   |

In the Euronext table the same columns end in `_lots` instead of `_mwh`; `total_mwh` is the
total converted to MWh. The verdict table's `volume_source` is the exchange the market's volume
is read from against that reference.

The coverage table has one row per screen market (and the Nordic reference): the futures area it
reads, the source, first and last trade date, missing dates, dates where the area listed fewer
contracts than on both neighbouring days, the start of the collector's run log, and runs that did
not end `ok` and were not re-collected.
