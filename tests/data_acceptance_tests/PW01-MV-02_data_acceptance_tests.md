# PW01-MV-02: Acceptance tests for downloaded data

Entry checks that every file in `data/raw/entsoe/SERIES/ZONE/YEAR.parquet` must pass before it reaches the model. The first target is Lingyu's calibration download (PW01-CD-07). Built on Hsiang-Wei's draft rules (PW01-CD-04).

**Status (30 Nov 2026):** merged to `main`, and **run on the real download** (885 files: 4 series x 36 zones x 2019-2025). Three rules were wrong for real ENTSO-E data and are fixed (section *First run on the real download*). After the fixes, 101 of 5,310 file-checks fail; every remaining failure is a real data problem, listed in `first_real_run_2026-11-30.csv`.

## Files

| File | Purpose |
|---|---|
| `tests/test_data_acceptance.py` | Everything in one file: the check functions, the six tests on real files, the self-check (one deliberate error per check) and the fake-data writer. |
| `tests/data_acceptance_tests/day_ahead_price_limits.csv` | Legal day-ahead min/max price by date, with sources. |
| `tests/data_acceptance_tests/known_capacity_drops.csv` | Plant closures that explain a drop in installed capacity (empty for now). Columns: `zone,column,year,reason`. |
| `tests/data_acceptance_tests/manifest.csv` | Names the check each fake file must trigger. The fake files themselves are not committed (4.9 MB); `python tests/test_data_acceptance.py --write-fake-data` rebuilds them in `tests/fake_data/`. |
| `tests/data_acceptance_tests/first_real_run_2026-11-30.csv` | Every failure of the first run on the real download: test, series, zone, year, finding. |

Requires `pandas`, `pyarrow`, `pytest`, and the repo's `harmonise` package (raw files are read through its adapter, see below).

## How to run

```
pytest tests/test_data_acceptance.py                      # everything
pytest tests/test_data_acceptance.py -k "not selfcheck"   # only the real data under data/raw/entsoe
pytest tests/test_data_acceptance.py -k selfcheck         # proof the checks work (no data needed)
pytest tests/test_data_acceptance.py -k "SE3 and 2024"    # one zone / year
ACCEPTANCE_DATA_ROOT=/other/path pytest tests/test_data_acceptance.py
python tests/test_data_acceptance.py --write-fake-data    # rewrite tests/fake_data
```

Hard failures are test failures. Soft findings (0.5-2 % missing, missing previous-year file) appear under "warnings summary". Each failure names the file, the check and where the problem is.

## The six tests (each takes one file)

| Test | Fails when | Notes |
|---|---|---|
| `test_timestamps` | Not timezone-aware UTC; not increasing; duplicates; timestamps outside the file's year; more than one step; `mtu_minutes` disagrees with the timestamps | Steps allowed: 15, 30 (Ireland SEM load and generation) or 60 min. A stretch of 4+ regular larger intervals counts as a second step; a single large interval is a gap (completeness handles it). |
| `test_completeness` | More than 2 % of values missing in any column | Expected 8,760 / 8,784 values per year, x4 for 15-minute data. Warns above 0.5 %. Lists every gap (first 10 shown). Null values count as missing. A file downloaded part-way through its year is judged up to `retrieved_at_utc`. |
| `test_clock_changes` | The March clock-change day does not have 23 hours of data, or the October one does not have 25 | Converted to Europe/Berlin (market time, per CD-04). Only the two clock-change days are judged; the message lists the missing slots. A short day elsewhere is an ordinary gap for `test_completeness`. |
| `test_plausible_values` | Day-ahead price outside the legal limits for that date; generation or demand below 0; installed capacity drops with no listed closure | Price check applies to series whose folder name contains `day_ahead` (raw `value` columns included, via the adapter). Capacity check compares with the previous year's file; if it is missing, only a warning. |
| `test_no_silent_gap_filling` | Same value repeated for more than 24 hours | Exactly 24 h passes, 25 h fails. Runs of exactly 0 are ignored (night-time solar). |
| `test_units_in_column_names` | A value column has no unit in its name, or its numbers are the wrong size for that unit | Magnitude uses the 99th percentile of the absolute values. Catches EUR/kWh stored as EUR/MWh, GW or kW stored as MW. Cannot catch ct/kWh (looks like a plausible EUR/MWh). "Largest generation column below 100 MW" is only a warning: real zones are that small. |

## How raw ENTSO-E files are read

The raw files keep the entsoe-py names: `value` (prices), `Actual Load`, and per technology `Solar` or `('Solar', 'Actual Aggregated')`, sometimes both in one file, plus `Actual Consumption` (self-consumption). Before the checks run, each raw file goes through the same adapter the harmonisation uses (`harmonise.adapters.from_entsoe`, switch `ADAPT_RAW_ENTSOE` in section 1). The adapter:

- names columns with their unit (`price_eur_mwh`, `load_mw`, `gen_solar_mw`), so the unit rule (CD-04 section 7) is judged on what the model receives;
- joins the two spellings of one technology, and makes the file fail if they disagree on the same timestamp;
- leaves self-consumption out (a warning reports any non-zero values).

`harmonise/build_screen.py` reads files the same way, so `data/processed/entsoe/data_test_log.csv` matches pytest.

## Proof that each test catches its error

Fake files are built in code (`test_selfcheck_*`) and also stored in `tests/fake_data/`. Every case contains one deliberate error, and the matching check must fail on it.

| Check | Deliberate errors |
|---|---|
| timestamps | naive (non-UTC) timestamps; duplicated hour; rows out of order; one row shifted by 30 min; 60/15-minute mix in a 2024 file (with and without `mtu_minutes`); wrong `mtu_minutes` |
| completeness | 3 % of rows deleted; a 10-day gap; 3 % nulls |
| clock changes | one October hour lost (24-hour day; only this check sees it, completeness passes); local wall-clock time labelled as UTC |
| plausible values | price 3,500 in 2021; price -600; negative generation; negative demand; capacity drop (and the same drop accepted once listed as a known closure) |
| silent gap-filling | 25 identical hours (price); 40 identical hours (generation) |
| units | price column named `price`; `gen_wind` without unit; price in EUR/kWh; load in GW; generation in kW |

Added after the real run: clean raw-shaped files for all four series pass every check; a raw `value` of 3,500 in 2021 fails the price limits; a raw price in EUR/kWh fails units; two spellings of one column are joined and pass, two that disagree fail; a 30-minute file passes; a gap on an ordinary day is not a clock error; a gap on the clock-change day is named.

Boundary and no-false-alarm tests also pass: 24 identical hours allowed; a zero run allowed; 1 % missing warns but passes; UTC-year edges not mistaken for short days; price limits switch exactly at the right hour (below).

**Verification runs**
- First version: 81 passed, 6 skipped, on pandas 3.0.2 and 2.2.3. Mutation check: loosening the completeness threshold, the repeat threshold and the load-unit rule each made the matching self-check fail.
- 30 Nov 2026: 61 self-checks pass (1 skipped: fake files not on disk). Switching the adapter off makes 7 of them fail; removing the 30-minute step makes 1 fail. The other test files still pass (119).

## First run on the real download (30 Nov 2026)

885 files under `data/raw/entsoe/` (day-ahead prices 236, total load 236, wind 230, solar 183; 36 zones; 2019-2025).

**Before the fixes:** 1,034 of 5,310 file-checks failed. Most failures came from the rules, not the data:

| Rule problem | Effect | Fix |
|---|---|---|
| Unit-in-name rule judged the raw entsoe-py names | all 885 files failed `units`, and the price-limit and unit-size checks never ran (they look for `price...`/`..._mw` names) | read raw files through the harmonise adapter (above) |
| Only 15 and 60 min allowed | all 16 Ireland (IE_SEM) load and generation files failed: ENTSO-E publishes them every 30 min | 30 min allowed |
| Clock check counted every 23-hour day in the year | any gappy day became a clock error (e.g. 88 "23-hour days" in IE_SEM load 2024) | only the two clock-change days are judged |
| Two spellings of one column judged separately | DE-LU 2021/2025 and DK 2021 looked 50-99 % empty | joined by the adapter (same rule as the harmonisation) |
| "Largest generation column < 100 MW means GW" | 34 small but real zones failed (SE1 solar ~10 MW, LV wind ~50 MW) | now a warning |

**After the fixes:** 101 file-checks fail in 88 files. All are real data problems (full list in `first_real_run_2026-11-30.csv`):

- **Prices:** all 236 files pass every check, including the legal limits (highest value: 4,000 EUR/MWh in EE, LT and LV on 17 Aug 2022, exactly the 4,000 cap in force that day, which is allowed).
- **Load:** passes everywhere except Ireland (3-35 % of half-hours missing every year 2021-2025) and single missing hours on clock-change days (FR, CZ, GR, DK 2025).
- **Clock-change days (71):** systematic, not random. Greece wind and solar miss 02:00-03:00 UTC on every March change day 2019-2025; Ireland misses the first hours of every October change day; the Swedish zones all lack 21:00 UTC on 27 Mar 2022. These look like DST handling at the source or in the download, so Lingyu should check them against the ENTSO-E website.
- **Completeness (28):** known holes: solar not reported in SE1-SE4 2021, FI 2022, LV 2023, HU and NO3 for most of 2019/2025, PL early 2020; Sardinia solar Oct-Dec 2021-2022 and scattered night hours 2023-2024; a missing month in IT-CSUD wind Oct 2025, Sardinia wind Jul 2024; NO5 wind Jul-Dec 2020; Ireland wind and solar.
- **Silent filling (11):** DK1/DK2 solar holds one value for 26 h from 2 Jun 2020 09:00 (through the night, so certainly filled); Estonian solar 2019 repeats 0.7 MW for months; Austrian wind 2020 and Italian NORD/CNOR wind hold 1-4 MW for 25-53 h.
- **Warnings worth a look:** 44 files switch from 60 to 15 minutes mid-year (accepted, flagged); several generation files carry large non-zero self-consumption, which the harmonisation drops.

## Day-ahead price limits (SDAC)

| Valid from (UTC) | Min | Max | Source |
|---|---|---|---|
| 2018-01-01 | -500 | 3,000 | ACER Decision 04/2017 |
| 2022-05-10 22:00 (delivery 11 May 2022) | -500 | 4,000 | automatic rise after the 3 Apr 2022 trigger |
| 2022-09-20 22:00 (delivery 21 Sep 2022) | -500 | 5,000 | automatic rise after 4,000 EUR/MWh in LT/LV/EE on 17 Aug 2022 (Nord Pool operational message, 23 Aug 2022) |

**Correction to my earlier draft:** it stopped at 4,000 and would have wrongly failed valid prices between 4,000 and 5,000 in late 2022.

**Still open:** ACER Decisions 01/2023 and 02/2026 set a 4,000 reference value with an automatic +500 step. I could not confirm the date the cap actually returned to 4,000, nor whether any later automatic change occurred, so the table stays at 5,000 for all later dates (permissive: it never gives a false failure, but would miss a value between 4,000 and 5,000 after the reset). Market Research should confirm and tighten. The check only covers SDAC zones.

## Assumptions to confirm (all editable in section 1 of the test file)

1. **Timestamp column** is `timestamp_utc`, marks the START of the interval, and a file holds one UTC calendar year. CD-04 does not fix any of these three.
2. **The 2025 day-ahead file may switch once from 60 to 15 minutes** (SDAC, delivery from 1 Oct 2025, 22:00 UTC on 30 Sep). This contradicts "one fixed step per file", but the market really switched. Every other file must have exactly one step.
3. **Series folder names** contain `day_ahead`, `generation`, `load` / `demand`, `capacity`.
4. **Runs of exactly 0** are not flagged as silent filling.
5. **Unit columns:** CD-04 section 3 keeps columns such as `value_eur` / `value_original`, while section 7 requires a unit in every column name. **Proposed resolution (30 Nov):** raw files keep the source names (section 3); the unit rule (section 7) applies after the harmonise adapter, which is what the tests now judge. Hsiang-Wei to confirm.
6. **30-minute data** (Ireland) is accepted as it is; the harmonisation averages it to hours.

## Known limitations

- A unit given in ct/kWh, or a small-size error inside the normal range, is not detected.
- Installed-capacity check needs the previous year's file next to it.
- A hole on a clock-change day is always reported as a clock error, even if it is an ordinary outage; the listed missing slots show which it is.
- The "stored in GW?" rule for generation is only a warning, so a whole generation file in GW would pass with a warning.

## Pull request and message to Lingyu

The tests themselves are on `main` (last change in PR #11, *accept one 60->15 min switch*). The fixes from the first real run are in the PR **PW01-MV-02: fixes after the first run on the real download**.

**Message to Lingyu:** I ran the acceptance tests on your whole download (885 files). Prices are clean. After fixing three rules that did not fit real ENTSO-E data, 101 checks fail in 88 files, all listed in `tests/data_acceptance_tests/first_real_run_2026-11-30.csv`. Could you check three things against the ENTSO-E website: (1) Greece wind/solar, 02:00-03:00 UTC missing on every March clock-change day; (2) Ireland, the first hours of every October clock-change day and 3-35 % of load missing in 2021-2025; (3) DK1/DK2 solar from 2 Jun 2020 09:00, one value held for 26 h. If the gaps are also on the website, they are source gaps and we leave them as they are; if not, a re-download should fix them. After each download, run `pytest tests/test_data_acceptance.py -k "not selfcheck"`.

**Done when:** the fix PR is merged, Hsiang-Wei confirms assumption 5, and Lingyu has answered the three questions above.
