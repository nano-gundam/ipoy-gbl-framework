# M&V response to PW04-CD-01 (Gate 2 monthly tables, Gate 4 futures liquidity)

From: Methodology & Validation · To: Coding & Data · Date: 7 Dec 2026, updated 11 Dec 2026 · **Status: draft for the M&V lead's sign-off**

**Update 11 Dec 2026.** The M&V lead settled three open questions: **Q-F10** the Gate 4 SE3 yardstick is the **Euronext SE3 EPAD** (reference `EURONEXT_SE3` in `futures_liquidity_verdicts_2026-11-27.csv`, PR 23); **Q-F9** SE3 getting worse is acceptable, so Gate 2 stays "no worse than SE3" with no floor; **Q-F8** Spain uses our own calculation (Coding & Data, ENTSO-E actual output). §2, §3 Q-C9, §4 question 1 and §5 are updated to match.
Replies to: Coding's hand-off "PW04-CD-01 Hand-off to Methodology & Validation" (7 Dec), `data/processed/indicators/gate2_pw04_tables_2026-11.md`, `gate2_pw04_notes_2026-11.md`, `futures_liquidity_2026-11-27_report.md`, all on `main` at 931e0b7.
Rules: `docs/methods/gate2-gate4-rules-pw04-draft.md` (PW04-MV-01).
Check: `metrics/mv_check_pw04_cd01.py`, output `data/processed/indicators/mv_check_pw04_cd01_2026-11.md`, test `tests/test_mv_check_pw04_cd01.py` (3 pass).

## 1. Validation result

M&V rebuilt every Gate 2 and Gate 4 number from Coding's committed CSVs with its own code. No function was shared with `metrics.gate2_monthly` or `metrics.futures_liquidity`.

| What | Rows | Result |
|---|---|---|
| Gate 2: months, share at least as good, share better, score per zone × indicator × window × 2022 setting | 104 | Matches exactly |
| Gate 2 verdicts (13 zones × 2022 in/out) | 26 | Matches: 26 PASS |
| Gate 4 liquidity: ratios, scores, verdicts (7 areas × 2 SE3 references) | 14 | Matches |

**M&V accepts the PW04-CD-01 tables as the Tier 1 inputs for Gates 2 and 4.** Coding also showed that 2019–2025 matches M&V's own `gate2_monthly_2025-12.csv` to 1e-6. Together these close the reproduction loop.

## 2. Settings: M&V decisions

The values marked **[choice]** in the draft are now fixed for the 7 Dec lock as follows.

| Setting | Decision | Reason / evidence |
|---|---|---|
| Valid month: 98% of hours; spread needs 90% of days | **Keep** | No zone loses its window: NL and DE-LU keep 11 of 12 recent months |
| Recent window | **Fix at the lock: Dec 2025 to Nov 2026** (see Q-C8) | |
| Historical window, minimum 48 months | **Keep** | |
| Tolerance: capture rate −2%, spread 0 | **Keep** | With a tolerance of 0, only DE-LU with 2022 excluded changes, to CONDITIONAL (check §2) |
| Score cut-offs: 60% and 40% | **Keep** | |
| Falling-trend flag below −2 points a year: reported, not scored | **Keep** | SE3 is −2.3 and carries the flag. LT improved to −1.6 and loses it |
| Crisis switch: 2022 removed from both windows and both trends; contract years 2022 and 2023 removed from the back-test | **Keep, and show both rows** | No Gate 2 or Gate 4 verdict changes between the two settings |
| Italy's reference zone: most onshore wind energy, chosen from the data on each run | **Keep the rule.** IT-SUD (75.2 TWh) | Gap to IT-CSUD (32.2 TWh) is large, so the choice is stable |
| Liquidity scores: ratio to SE3 ≥ 1 scores 2, ≥ 0.5 scores 1 | **Keep** | |
| Futures window | **Accept the whole archive (6 Aug to 27 Nov 2026, 82 trade dates) in place of the 2-month window.** Gate 4 liquidity is **provisional** until 6 months of history exist | Over two months, SE3 zonal traded on too few days to give a ratio |
| Futures SE3 reference | **Euronext SE3 EPAD (`EURONEXT_SE3`) is the yardstick** (settled 11 Dec, Q-F10). EEX SE3 zonal and both Nordic system contracts are sensitivity rows only | Result on PR 23's table: **PL and LT FAIL**, all other markets PASS. See futures question 1 |
| A null EEX volume read as "did not trade" | **Accept** | EEX never writes a zero, so nothing better is possible |

The rules draft will be updated to say this: it still names a 2-month futures window.

## 3. Answers to Q-C7 to Q-C10

**Q-C7. Re-download the four gaps? Yes, all four.**
- **NL and DE-LU, 21 Nov 2026 prices.** Re-download now. These are outside the 2019–2025 lock.
- **IT-CSUD Oct 2025, IT-SARD Jul 2024, PL 2019 wind.** Re-download as a logged amendment to the lock:
  - one commit with only those files;
  - a diff report showing that no other cell of the 2019–2025 locked files changed;
  - a re-run of `gate2_pw04_tables`.
- Expected effect: three more valid months. No verdict can move, because every zone already passes with those months missing.
- **ES April 2025 stays ND.** That is the 28 April blackout, not a gap.

**Q-C8. Fix the recent window or let it move? Fix it at the data-lock month: Dec 2025 to Nov 2026.**
- The window decides verdicts. IT-NORD is CONDITIONAL with the window ending Dec 2025 and PASS with the window ending Nov 2026.
- The verdicts shown on 11 Dec and in the Tier 1 table must therefore come from one frozen window.
- Later runs may move the window, but only as a new, dated version of the tables. The window's last month goes in the file name, as now.

**Q-C9. Every zone passes. Is that intended, or should we add an absolute floor? Intended for now. No floor in the score.**
- M&V tested the obvious floors on the recent mean capture rate:
  - **0.85:** only SE3 (0.79) falls below. LT is just above, at 0.853.
  - **0.80:** again only SE3 falls below.
- A floor would therefore fail only the benchmark. The brief says SE3 must pass every gate.
- The stricter reading, "share of months strictly better than SE3", fails SE3 by construction (margin 0 every month). It also turns DE-LU CONDITIONAL with 2022 excluded.
- **Decision:**
  - Gate 2 stays relative to SE3 and is allowed not to separate the screen countries. It has no deal breaker; the separation comes from Gates 3–5.
  - The own-trend flag and share_better stay in the table beside the verdict, so a falling market is still visible.
  - Settled 11 Dec (Q-F9): SE3 getting worse is acceptable. SE3 stays the bar; no absolute floor or trend limit is added.

**Q-C10. Make back-test EV ND below a minimum number of contract years? Yes.**
- Apply dictionary v1's minimum: at least 5 contract years with 2022 included, and at least 3 with it excluded.
- Below that, report EV as **ND**, with the value in brackets as context.
- Today this makes IT-CALA and IT-SARD ND on both settings. Neither is Italy's reference zone, so no verdict changes.
- EV stays reported, not scored.

## 4. Answers to the futures report's questions (1–11)

1. **SE3 reference.**
   - Scoring uses the **Euronext SE3 EPAD** (`EURONEXT_SE3`), settled 11 Dec (Q-F10). It is the zonal leg of an SE3 hedge, on the exchange where most Nordic hedging trades.
   - Verdicts against it (PR 23, whole window): SE3, NL, DE, ES, IT PASS; **PL FAIL** (Quarter 0.047, Year 0.0); **LT FAIL** (Quarter 0.013, Year 0.0). Year and Quarter both score 0, so this is the Gate 4 deal breaker. Gate 4 stays provisional (82 trade dates).
   - EEX SE3 zonal stays as a sensitivity row: there PL and LT would be CONDITIONAL.
   - Against the Nordic system contract SE3 fails itself, and so does PL. The check's §4 shows this in both views. A yardstick the benchmark fails is not usable, so the Nordic system contract stays as a sensitivity row only.
2. **Window and average.** The few months of 2026 are enough for a **provisional** Tier 1 verdict. Read the average over **every trade date**, so days without a trade count as zero, because thinness is what we measure.
3. **OTC trading.** Caveat only in Tier 1. No adjustment without a published source per market.
4. **Thin SE3 yardstick.** Read the **whole-window ratio only**. The monthly ratios stay in the file as context.
5. **Euronext lots to MWh.**
   - Please convert: MWh = lots × lot size (MW) × hours in the delivery period.
   - Take the lot size from Euronext's published contract specification and cite it in the report.
   - Then add LT, and the Euronext SE3 EPAD on the SE3 side of the ratio.
   - Until then, LT stays ND, so it is CONDITIONAL, never FAIL.
6. **All listed contracts or common delivery periods?** All listed contracts is the headline; common delivery periods is a sensitivity. They give the same verdict for every area (check §4).
7. **One Italian futures market for all seven Italian zones?** Yes. EEX IT (PUN-based) gives one verdict for all seven zones, and Italy is scored once.
8. **Open interest.** Context only, not scored.
9. **Base only?** Yes. SE3 has no Peak contract to compare with.
10. **Null read as no trade.** Accepted, as in §2.
11. **Does EEX volume include OTC trades registered for clearing?** To Flower or Coding: please check the EEX definition and note the answer in the report's caveats. It cannot change a verdict, because DE, IT, ES and NL beat SE3 by factors of 57 to 32,500.

## 5. Other points in the hand-off

- **Spain against KYOS.** Our 2025 onshore capture rates sit 4 to 23 points above KYOS. Prices match, so the gap is in the generation profile, as Coding says. Q-F8 settled 11 Dec: we use our own calculation (Coding & Data), so our ENTSO-E zone-level onshore profile remains the Gate 2 input. Mean monthly gap by year: +3.0, +4.2, +4.1, +3.4 (2019–22), +9.4 (2023), +15.9 (2024), +14.2 (2025), +20.4 (2026 Jan–Oct); cause still unconfirmed. KYOS is reported as a cross-check in the Tier 1 notes.
- **Q-C1 to Q-C6.** M&V takes Coding's answers as given. The input fixes asked for in the draft are delivered:
  - Euronext volume carried as lots;
  - IT added for futures;
  - volumes summed over the window;
  - complete months of 2026 downloaded;
  - IT-CALA 2019–2020 read as "zone did not exist".

## 6. What Coding does next

1. Re-download and amend as in Q-C7, then re-run the tables. The file name stays `_2026-11`.
2. Apply the Q-C10 minimum to the EV table.
3. Done in PR 23 (lots to MWh, four SE3 references). Make `EURONEXT_SE3` the scored reference in the Tier 1 table and the dashboard default; keep the other three as sensitivity rows. Cite the Euronext lot-size clause (1 MW per lot) in the report.
4. Mark Gate 4 liquidity "provisional (82 trade dates)" in the Tier 1 table.
5. Re-run `python -m metrics.mv_check_pw04_cd01`. It must still report zero differences.
