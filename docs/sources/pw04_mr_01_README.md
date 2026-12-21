# PW04-MR-01: Market Research files and which one to use

Task: PW04-MR-01, Market Research. Covers Gates 1, 3 and 5 for SE3, NL, DE-LU, ES, IT, PL and LT.
Status: **draft**. Methodology & Validation has not given its final sign-off.

| File | Version | Use it for |
|---|---|---|
| `pw04_mr_01_seven_market_gate_screening_v1_9.xlsx` | v1.9, 15 Dec 2026 | Scores and gate verdicts (latest) |
| `pw04_mr_01_tests_v1_9.csv` | Made from the v1.9 workbook | The same tests as a table that code can read: one row per test |
| `pw04_mr_01_evaluation_framework_operational_manual_v1_5.md` | v1.5 revised, 29 Nov 2026 | Method, proposed thresholds, rule that combines the gates (section 2.4) |
| `pw04_mr_01_seven_market_consolidated_scorecards_v1_5.md` | v1.5 revised, 29 Nov 2026 | Country guides, source maps, Eurostat 2024 demand table |

**If two files disagree, v1.9 is the newer one.** The gate verdicts differ in one place: Spain Gate 1 is PASS in v1.5
and CONDITIONAL in v1.9 (Methodology ruling R-04). Some scores also changed, for example SE3 G5-01 (1 to 2) and
Italy G5-04 (2 to 1).

`gate-checklists-v1.md` and `gate-scorecards-7markets-v1.md` stay in this folder as history. The app reads
scores, verdicts and links from the v1.9 CSV, and the longer evidence text from the v1.5 scorecards.

## The CSV

105 rows are the 15 tests for each of the 7 markets. 6 more rows are Luxembourg evidence (`scope` = `LU only`),
which has no score of its own. G3-03 (futures) is not there: futures liquidity is now tested only in Gate 4.

- `score_v1_9`: 2, 1, 0 or ND (no evidence). `previous_score` is filled only where the workbook notes a change.
- `gate_verdict_v1_9`: the verdict of the whole gate, repeated on each row of that gate.
- `market_result_v1_9`: the workbook's result for Gates 1, 3 and 5 together, repeated on each row of that market.
- There is no pass or fail per test. The manual (section 6) says it must not be worked out from the score, and
  the workbook does not give it.

## Not finished

- PPA and corporate PPA volumes, and their share of the market, for all seven markets.
- Grid fees as a number compared with SE3.
- A number for "weak" PPA activity (P-G3-02).
- Gate 2 and Gate 4 columns, and the overall Tier 1 verdict.
- The manual and scorecards mention `03_Data_and_Scripts/eurostat_2024_8markets.csv`. It is not in the repository.
