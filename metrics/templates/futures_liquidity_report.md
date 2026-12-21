# Futures liquidity for Gate 4 (PW04-CD-01, Part B)

Built on ${built} UTC from `${archive}` (table version ${schema}).
EEX trade dates: ${first} to ${last}, ${n_days} days.

Files:

- `${main_file}`: EEX Base, in MWh, with the ratios to SE3
- `${peak_file}`: EEX Peak and PeakMo-Su, in MWh
- `${lots_file}`: Euronext, in lots, with the total volume also in MWh
- `${coverage_file}`: coverage and the screen-market to futures-area map
- `${verdict_file}`: Gate 4 liquidity scores and verdicts (PW04-MV-01 draft rule)
- `${common_file}`: Base volume per market and exchange over the trade dates both
  exchanges have, so EEX and Euronext totals cover the same days. `max_trades` is the lots
  traded: each trade is at least one lot, so there were at most this many trades. Neither
  exchange publishes trade counts for free.

**What this is.** Exchange-cleared futures volume per market, compared with SE3. Flower named
thin futures trading a deal breaker on 23 Nov 2026, so Gate 4 compares each screen market's
futures liquidity with SE3's, which is already thin. These tables are the numbers that rule will
read. The rule itself, and whether the test is scored in Tier 1, are Methodology's to decide.
No futures price here is used for any forecast.

## Headline: Base, whole window, Month / Quarter / Year

${headline}

*days traded*: share of trade dates with any volume. *avg MWh/day*: over every trade date.
*÷ SE3 zonal*, *÷ Nordic*: the market's volume over SE3's on the same trade dates.

## Gate 4 liquidity verdict (PW04-MV-01 draft rule §3)

${verdicts}

Each product's whole-window ratio to the reference scores 2 (≥ 1), 1 (≥ 0.5) or 0 (below).
**FAIL** if Year and Quarter both score 0, **PASS** if all three score 2, otherwise
**CONDITIONAL**. **The Gate 4 verdict is the one against `${gate4_reference}` (${gate4_reference_label})**,
set as `se3_reference` in `config/thresholds_pw04.csv`. The rule is also applied against the other
references, for comparison only; they are never combined: `SE3` (EEX SE3 zonal), `NORDIC` (EEX Nordic system),
`EURONEXT_SE3` (Euronext SE3 EPAD) and `EURONEXT_NORDIC` (Euronext Nordic system).

- **One exchange per ratio.** A market's volume comes from the reference's exchange when the
  market trades there, otherwise from the exchange that lists it (`volume_source`). Volumes of
  the two exchanges are never added.
- **Same trade dates.** Each ratio reads only the trade dates both sides have. Against a Euronext
  reference, EEX volumes count only on dates with a final Euronext reading.
- **Euronext in MWh.** Lots × ${lot_mw} MW × hours in the delivery period (CET/CEST, so a month
  with the March clock change has one hour less). The lot size is `euronext_lot_mw` in
  `config/thresholds_pw04.csv` (question 5). Source: [Euronext contract specifications, Nordic and Baltic
  (EPAD) power futures, 29 August 2025](https://connect2.euronext.com/sites/default/files/it-documentation/29-august-2025-contract-specifications-nordics-and-baltic-epad-power-derivatives.pdf).
  The line "Trade Lot" gives 1 MW, and the line "Contract Underlying size" says that the contract size in MWh
  depends on the delivery hours and the lot size. Both lines are the same in the sections used here:
  2.1, 2.2 and 2.3 (system price Year, Quarter, Month; pages 4, 6 and 8) and 2.6, 2.7 and 2.8 (EPAD Year,
  Quarter, Month; pages 14, 16 and 18).
- A product the area does not list counts as 0; an area with no futures is ND, never FAIL.
  The draft rule reads a two-month window; this table reads the whole archive window (question 2).

## Euronext, in lots: Base, whole window, Day / Week / Month / Quarter / Year

Trade dates ${eu_first} to ${eu_last} (${eu_days} with a final reading). LT trades only here.

${lots_headline}

The CSV also gives `total_mwh`, the lots converted to MWh as in the verdicts. The Nordic row is
the system contract; the SE3 and LT rows are their EPAD contracts. `–`: not listed.

## Read this before using the numbers

- **No yearly history.** The archive starts on ${first}. "Per year" means 2026 to date, about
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
- **The collector's run log starts ${run_log}.** Earlier trade dates were backfilled in one run,
  so a partial collection before then could not be detected. Euronext snapshots not yet loaded
  into the archive have no run log; their coverage is judged from the readings alone.

## Coverage

Screen market to futures area:

${mapping}

- Markets read from Euronext only (lots table and verdicts): ${euronext}.
- Markets with no futures in any source: ${no_futures}.
- Trade dates missing for a market: ${gaps}.
- Collector runs that did not end `ok` and were not re-collected: ${problems}.

## How this was built

```
gh release download eex-db --pattern power_futures.sqlite --repo nano-gundam/ipoy-euronext-collector --dir ~/data/ipoy
git clone --filter=blob:none --sparse https://github.com/nano-gundam/ipoy-euronext-collector ~/data/ipoy/ipoy-euronext-collector
git -C ~/data/ipoy/ipoy-euronext-collector sparse-checkout set data/raw
python -m metrics.futures_liquidity --archive ~/data/ipoy/power_futures.sqlite \
    --euronext-dir ~/data/ipoy/ipoy-euronext-collector/data/raw
```

The archive is the collector's official database (`eex-db` release, refreshed daily). Euronext
readings come from the archive (loaded up to ${eu_loaded}) and from the raw two-hourly snapshots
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

1. **Which volume counts as SE3's liquidity?** *Settled on 11 Dec 2026: the Euronext SE3 EPAD.* The EEX
   SE3 zonal contract and the two Nordic system contracts are still scored, for comparison only.
   The venue matters: the Euronext SE3 EPAD traded on ${se3_eu_share} of trade dates
   (Month / Quarter / Year, from ${eu_first}), the EEX SE3 zonal contract on ${se3_eex_share}
   (from ${first}). On EEX alone, SE3 looks thinner than it is.
2. **Is a window of a few months of 2026 enough for a Gate 4 deal-breaker test,** or is the test provisional
   until more history builds up? And which daily average should the rule read: over every trade
   date, or over the days with a trade? *(Methodology and Flower)*
3. **How is the OTC share handled:** a caveat only, or an adjustment from a published source?
4. **SE3 zonal is too thin to be a stable yardstick.** Most monthly ratios to it are empty and the
   rest swing widely. Should the rule read the whole-window ratio only, or use the Nordic system
   contract as the yardstick?
5. **Euronext lots to MWh.** Euronext publishes volume and open interest in lots. The working
   lot size is ${lot_mw} MW per delivery hour, from the Euronext specification of 29 Aug 2025 (sections cited
   above). Checked on 21 Dec 2026: Euronext's [EPAD page](https://live.euronext.com/en/resources/contracts-specifications/power-derivatives-futures-epad)
   also gives 1 MW as the unit of trading. Methodology still has to confirm the value.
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
