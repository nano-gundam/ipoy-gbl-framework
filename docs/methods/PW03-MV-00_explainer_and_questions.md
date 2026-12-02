# PW03-MV-00: Gate 2 in plain words, and the questions we need answered

For: every group (Coding & Data, Market Research, Flower via Aida) · Status: v1, 30 Nov 2026
Detail: `reference-portfolio-spec-v1.md`, `metric-dictionary-v1.md`

## 1. What we are testing

In each country we imagine the same small book. We buy all the power from a **100 MW onshore wind park** at a fixed price. We sell **40% of its expected output as a flat, around-the-clock block** to a company at a fixed price. And we run a **25 MW / 100 MWh battery** on the side. Gate 2 asks one question: *does this book earn and risk about the same here as in SE3, where Flower already does it?*

## 2. Each term as a rule anyone can use

| Term | What it means | The rule |
|---|---|---|
| **SE3 (benchmark)** | Southern-central Sweden, where Flower already trades GBL | Every country is compared with SE3. "As good as SE3" means "as good as a risk we already accept". SE3 always passes |
| **Capture rate (G2-01)** | Price the wind actually earns ÷ average price. 0.90 means wind earns 90% of the average price, because it blows most when power is cheap | Average 2023–2025. If it is more than 2% below SE3's, the country gets a conditional. More than 5% below is a fail, unless the full 2019–2025 average disagrees |
| **Back-test return (G2-02)** | We sign the contract each year at last year's prices, then see what happens this year. Return = profit ÷ what we pay the wind park | Take the worst of the six years 2020–2025. If it is more than 2 points worse than SE3's worst year, conditional. More than 5 points worse, fail |
| **4-hour spread (G2-03)** | The average of the 4 most expensive hours minus the 4 cheapest, each day. Roughly what the battery can earn per MWh per day | If it is at least SE3's, pass. 80–100% of SE3's, conditional. Below 80%, fail. This one alone never makes the whole gate fail |
| **Points of return** | One point = 1% of the year's payment to the wind park | All Gate 2 and Gate 4 limits are in points, so a country with high prices is not punished just for being expensive |
| **Scores 2 / 1 / 0 / ND** | Pass / conditional / fail / not enough data | Same as Market Research's checklists. ND is not zero |
| **Gate verdict** | PASS / CONDITIONAL / FAIL | FAIL only if capture rate or back-test return scores 0, and the fail holds on both time windows. CONDITIONAL if either scores 1 or ND. Otherwise PASS |
| **Italy rule** | Italy has 7 price zones | Italy gets one verdict, from the zone with the most onshore wind (today IT-SUD). The other six are listed beside it |
| **Strike rule** | How the two fixed prices are set | Past years: last year's average price, and last year's capture rate × that price. Future years: the futures price, averaged over the last two months |
| **EV (Gate 4)** | Average return over at least 200 simulated years | Shown in % and in EUR |
| **ES95 (Gate 4)** | Average return of the worst 5% of simulated years (the worst 10 of 200) | The main risk number. Same 2 / 5 point limits against SE3 |
| **Implied risk premium (Gate 4)** | The extra EUR/MWh we would need to charge the baseload customer for the worst 5% of years to break even on average | Reported, not scored. The break-even target needs Flower's confirmation |

## 3. Verdicts in one line each (15 Nov data)

- **NL, DE-LU, ES, IT (IT-SUD), PL: PASS.** Wind earns at least as well as in SE3, the worst year is milder than SE3's, and the battery spread is wider.
- **LT: CONDITIONAL.** Wind earns 5.3% less than in SE3 over 2023–2025, and it keeps falling as more wind is built. Gate 5 evidence on the build-out decides whether that continues.
- **Honest caveat.** SE3's own worst year (2020) and its battery spread are the weakest of the seven markets. So today only the capture rate really separates countries. If Flower wants a stricter bar, we tighten the 2 / 5 point limits, not the method.

## 4. Questions

### To Coding & Data (Fernando Monárdez)

| # | Question | Why it matters | Needed by |
|---|---|---|---|
| Q-C1 | Please review and merge `metrics/gate2_verdict.py` and `tests/test_gate2_verdict.py`, and add the test file to the CI "must pass" step | Makes the verdicts reproducible at the lock | 30 Nov |
| Q-C2 | Can you freeze `gate2_screen_2026-11-15.csv` as the lock input, or re-run the screen and tell us the new file date? | All verdicts above cite this file | 30 Nov |
| Q-C3 | We need **zone-level onshore capacity (14.1.A, B19)**. `capacity_values_detail.csv` is per country (e.g. SE, not SE3), and IT is not split by zone | Spec item 1 scales the wind profile by zone capacity | Phase 2 start |
| Q-C4 | IT-SARD 2024 and IT-CSUD 2025 onshore wind fail the 98% rule, and PL 2019 too. Can the gaps be re-downloaded or explained? | IT-SARD has no G2-02 score. PL's back-test has 5 years, not 6 | Before the Dec deliverable |
| Q-C5 | Gate 4 engine: implement EV / ES95 / RP as spec v1 §4, and reproduce the known answer (ES95 −0.0955, RP 10.146875 EUR/MWh) | Definitions are now frozen | Phase 2 |
| Q-C6 | The forward file is dated 23 Oct. Please refresh it before the Flower review and stamp the new evaluation date | Reporting rule: no mixed evaluation dates | Before the Flower review |
| Q-C7 | For Italy, can we get the national PUN series (GME) beside the zonal prices? | Needed if Flower confirms the cPPA settles at PUN (Q-F3) | If Q-F3 = PUN |

### To Market Research (Xiao)

| # | Question | Why it matters |
|---|---|---|
| Q-M1 | Please cite the Gate 2 verdicts and context columns from `gate2_country_verdicts_2026-11-15.csv`. Do not recompute them in the scorecards (your checklist v1 "Gate 2 boundary") | One source of truth |
| Q-M2 | Can you confirm the scales match: 2 / 1 / 0 / ND items, ND ≠ 0, FAIL only on a predefined KO? We kept Gate 2 on exactly your reading | All four gates on one scale |
| Q-M3 | Your Italy seven-zone scan: does it also point to IT-SUD as the main onshore-wind zone? If it points elsewhere, we need to talk before the sign-off | Our Italy rule picks IT-SUD from ENTSO-E data |
| Q-M4 | LT: what do G5-01 and G5-02 say about further wind build-out and battery and flexibility growth? | This decides how LT's Gate 2 condition is read |
| Q-M5 | G3-03 futures liquidity for LT and PL: are there usable Cal baseload contracts? | Future-year strikes need a forward price |

### To Flower (via Aida)

| # | Question | Default if no answer |
|---|---|---|
| Q-F1 | Is "no worse than SE3 by more than 2 points (pass) or 5 points (fail)" the right bar? Or should a new country have to beat SE3? | 2 / 5 points |
| Q-F2 | Loss limit for the implied risk premium: should the worst 5% of years break even (L = 0), or may they lose up to x% of the PPA payment? | L = 0 |
| Q-F3 | Italy: would a baseload customer settle at the national PUN or at the zonal price? | Zonal |
| Q-F4 | Is it acceptable that a fail must hold on both the 2023–2025 and 2019–2025 windows before it counts as a KO (the LT case)? | Yes |
| Q-F5 | Battery: is the day-ahead spread enough for the screen, or do ancillary-service revenues need to be in Gate 2 already? | Spread only, AS revenues in Gate 4 |
| Q-F6 | Imbalance cost: still left out, or a per-zone EUR/MWh figure? | Left out |
| Q-F7 | Producer price for future years: last year's capture rate, a 3-year average, or Flower's own view? | Last year's |

## 5. Sign-off pack to Flower (via Aida), after the MR review on 16–17 Nov

1. Spec v1 and dictionary v1 (frozen definitions).
2. The country × gate matrix: Gate 2 from this note, Gates 1, 3 and 5 from Market Research's scorecards.
3. The LT condition and the SE3-anchor caveat, written out as above.
4. Q-F1 to Q-F7, with the defaults we will use if there is no answer.
