# PW04-MR-01 — Green Baseload Market Screening: Evaluation Framework & Operational Manual (`Revised PW04-MR-01 — M&V Review Draft`)

**Notion Title:** PW04-MR-01 — Gate 1–5 Evaluation Framework & Operational Manual (`Revised PW04-MR-01 — M&V Review Draft`)  
**Document ID:** PW04-MR-01-Framework-v1.5 (Revised Draft)  
**Version:** `Revised PW04-MR-01 — M&V Review Draft` (Upgraded from `v1.5`, 27 Nov 2026, aligned with *iPoY PW04 Task Briefs (revised)*, 25 Nov 2026; historical baseline: `PW03-MR-00` / `gate-checklists-v1.md`)  
**Date:** 29 November 2026 *(preserving audited `v1.5` Part B cut-off of 25–27 Nov 2026)*  
**Prepared by:** Market Analysis Team (`MKT`) — Xiao Wu (Leader: `SE3`, `NL`, `DE-LU` & Integration) | Aida Rojas Obregón (`ES`, `IT`) | Fersito (`PL`, `LT`)  
**Target Markets (`1 + 6`):** `SE3` (Benchmark), `NL`, `DE-LU`, `ES`, `IT`, `PL`, `LT`  
**Two-Layer Renewable Technology Scope (`[Proposed / Pending M&V Approval]`):**  
1. **Reference Portfolio & 13-Zone Gate 2 / Gate 4 Modelling:** Strictly **Onshore Wind only** (`100 MW onshore wind + 100 MWh / 25 MW BESS + baseload cPPA sized at 40% of expected annual onshore wind generation`).  
2. **Gate 3 & Gate 5 Market Screening:** Tracked and displayed **separately for Onshore Wind vs. Solar PV** (`[Scope Exclusion: offshore wind strictly excluded from all capacity, generation, PPA numerators, and 2030 targets]`). Solar PPA examples must not be assumed equivalent to onshore-wind supply maturity, and Gate 5 must display onshore-wind trajectory independently so rapid Solar build-out does not mask wind deceleration. Whether Solar PV can support formal Gate 3 / Gate 5 `PASS` is elevated for M&V adjudication under **`R-08`**.  
**Governance Status & Revised Milestone Schedule (`[Proposed / Pending Approval]`):**  
* **`Mon 30 Nov`:** Coding & Data (`C&D`, `PW04-CD-01`) delivers harmonized Gate 2 + futures datasets to `M&V`.  
* **`Tue 1 Dec (20:00)`:** Internal Cross-Team Review — `MKT` submits proposed Gate 3 / Gate 5 thresholds (`§7.1`) and `R-01`–`R-09` register (`§8`) to `M&V`; `M&V` delivers draft Gate 2 / Gate 4 rules to `C&D`.  
* **`Wed 2 Dec`:** Team sends revised scope definitions and priority calibration questions (`§9.3`) to Flower.  
* **`Mon 7 Dec`:** `C&D` delivers Gate 2 & Gate 4 conclusions to `MKT`; `MKT` submits fully-sourced Tier 1 summary table to `M&V`; **`16:00` Flower call** agrees the **new Data Lock date** *(note: the formal **Lock Register** and **1-page Change-Control SOP** are led by `M&V` under `PW04-MV-01`, not authored by `MKT`)*.  
* **`Tue 8 Dec (20:00)`:** Three-team internal 10-minute walkthrough (`MKT`, `M&V`, `C&D`).  
* **`Fri 11 Dec`:** Flower Sweden Study Visit (incl. futures price-modelling session).  
* This manual is a traceable market-screening framework, not a legal opinion, investment recommendation, or Gate 2 revenue model.

---

## 1. Framework Evolution (`v1 -> Legacy v1.5 -> Revised PW04-MR-01`) & Scope Lock

This manual upgrades `gate-checklists-v1.md` (`Proposed v1`) and `v1.5` (27 Nov) into **`Revised PW04-MR-01 — M&V Review Draft`**, preserving backward continuity across the 16 audited country checks in Deliverable 2 Part B while aligning governance with the five-gate Tier 1 architecture (`[Proposed / Pending Approval]`).

| Governance Dimension | `Legacy v1 / v1.5` (`PW03-MR-00` / 27 Nov) | `Revised PW04-MR-01 — M&V Review Draft` (`[Proposed / Pending Approval]`) | Reason for Upgrade |
| :--- | :--- | :--- | :--- |
| **Renewable Technology Scope** | Prioritised onshore wind + solar PV equally with offshore wind excluded (`[Scope Exclusion: offshore wind excluded]`). | **Two-layer boundary:** Reference Portfolio (`100 MW onshore wind + 100 MWh / 25 MW BESS + baseload cPPA sized at 40% of expected annual onshore wind generation`) & 13-zone Gate 2/4 = **Onshore Wind only**; Gate 3/5 separate **Onshore Wind vs. Solar PV**; Offshore strictly excluded; Solar eligibility in G3/G5 escalated as **`R-08`**. | Prevents Solar PV PPA deals or Solar build-out from masking onshore-wind supply or trajectory weakness (`PL`, `ES`, `IT`). |
| **Combining Architecture** | Legacy `v1.5` used `MKT Screening Status (G1/G3/G5 only)` + a draft 4-gate (`G1/G2/G3/G5`) table. | **Draft Five-Gate Tier 1 Combining Rule (`G1–G5`)** (`§2.4`): **Gate 4 (Futures Liquidity Deal-Breaker)** elevated to standalone Tier 1 Gate; `SE3` must pass all 5 Gates; legacy `G1/G3/G5 only` tagged **Legacy / Historical**. | Aligns with revised task briefs separating `Gate 4` from `Gate 3` (`G3-03`) without double counting. |
| **Score Update Policy** | `v1.5` evidence-backed updates using `New (v1: Old)` notation. | **Audited `v1.5` Part B scores locked as MKT baseline** (zero teammate re-scoring in this draft); future lock governance handled via `PW04-MV-01` Lock Register & 1-page Change-Control SOP (`7 Dec`). | Protects teammate analytical integrity while awaiting `C&D` (`7 Dec`) and `M&V` (`1 Dec`) sign-off. |
| **New Gate 3 / Gate 5 Quantitative Thresholds** | `v1.5` left Flower `23 Nov` proposals as non-scoring `v2` context. | Formal **`§7.1 Proposed Thresholds for New Gate 3 & Gate 5 Tests`** (`[Proposed for M&V Review — Pending Approval]`) submitted for `Tue 1 Dec` M&V review, distinguishing `G1-04` regulatory rules from Gate 5 relative BESS grid-fee multipliers. | Delivers `MKT`'s `1 Dec` threshold proposal without prematurely scoring unapproved cut-offs. |
| **Gate 2 & Gate 4 Interface** | Descriptive 2025 annual CSV snapshot only; no crisis-switch boundaries. | Dual-score Gate 2 design (**Recent Score** incl. `Partial-Year` 2026 complete months vs. **Historical Score** `2019–2025`), explicit **2022 Crisis Switch** & `2023 Contract Year Strike` boundary (`§7.2`), and harmonized Gate 4 (`M/Q/Y`) prerequisites. | Prevents invalid cross-venue futures comparisons and isolates 2022 crisis effects strictly to time-series models. |
| **Energy Unit & Data Reproducibility** | $1\text{ TWh} = 3,600\text{ TJ} = 3.6\text{ PJ} = 1,000\text{ GWh}$; live 2024 Eurostat `nrg_bal_c`. | Unchanged strict unit identity and dual-timestamp reproducibility, accompanied by `03_Data_and_Scripts/eurostat_2024_8markets.csv` and `03_Data_and_Scripts/gate2_screen_2026-11-15.csv`. | Preserves verified `0.000000 TWh` Eurostat precision across all 8 geographies. |

---

## 2. Two-Layer Screening Architecture, Scoring Rules & Five-Gate Combining Logic

### 2.1 Score Scale & Notation Discipline

| Score | Meaning | Operational Usage Rule |
| :---: | :--- | :--- |
| **`2`** | **Favourable** | Verified evidence clearly supports the criterion and confirms an operationally usable route. |
| **`1`** | **Partly favourable / Manageable** | The route or market exists, but material limitations, conditions, delays, congestion, or partial evidence gaps require management or diligence. |
| **`0`** | **Unfavourable / Weak** | Reliable evidence confirms a material weakness or barrier. **A score of `0` is NOT automatically a hard KO or `FAIL`.** |
| **`ND`** | **Not determined** | Evidence is missing, insufficiently reliable, or unavailable at the required geographic level. **`ND` is never treated as `0` and never triggers `FAIL`.** |

* **No Decimals, No Averaging:** Decimal scores and arithmetic averages across the 16 criteria are strictly prohibited.
* **Transparent `v1.5` Upgrade Notation:** Whenever verified primary evidence updated a `v1` score in the `v1.5` baseline, Deliverable 2 Part B displays **`New (v1: Old)`** (for example, `1 (v1: ND)` or `2 (v1: 1)`), logged in Section 5 and parsed into scalar fields upon dashboard ingestion (`§6`).
* **No Unapproved Threshold Overrides:** Unapproved `§7.1` proposed thresholds (`[Proposed for M&V Review — Pending Approval]`) must **not** be used to unilaterally rewrite audited `v1.5` Part B scores prior to `M&V` sign-off (`Tue 1 Dec`) and `C&D` quantitative delivery (`Mon 7 Dec`).

### 2.2 Layer 1 (Five Mandatory Baseline Checks) vs. Layer 2 (Supporting Diagnostic Checks)

* **Layer 1 — Five Mandatory Baseline Checks:** Foundational commercial and market-entry requirements. If any Mandatory check scores `0` or `ND`, the corresponding Gate cannot receive `PASS` and defaults to `CONDITIONAL` (unless a confirmed hard KO mandates `FAIL`).

| Gate | Check ID | Mandatory? | Core Commercial / Regulatory Rationale |
| :--- | :---: | :---: | :--- |
| **Gate 1** | `G1-01` | **Yes** | Flower requires a workable BRP and wholesale market-access route, either directly as a foreign entity or through a realistic local partner. |
| **Gate 1** | `G1-07` | **Yes** | Corporate baseload and/or pay-as-produced PPA contracting structures must be legally and practically executable. |
| **Gate 3** | `G3-01` | **Yes** | Sufficient non-residential / I&C electricity demand (`FC_IND_E + FC_OTH_CP_E` and `FC_E - FC_OTH_HH_E`) is foundational to commercial scalability. |
| **Gate 3** | `G3-02` | **Yes** | Documented corporate PPA activity demonstrates real buyer appetite *(Onshore Wind vs. Solar PV separated; see `R-08`)*. |
| **Gate 5** | `G5-01` | **Yes** | A sustained onshore wind (and separately displayed solar) build-out trajectory is necessary for long-term Green Baseload supply scalability *(see `R-08`)*. |

* **Layer 2 — Eleven Supporting Diagnostic Checks (`G1-02` to `G1-06`, `G3-03 [Legacy v1/v1.5 Reference]`, `G3-04`, `G5-02` to `G5-05`):** Non-mandatory diagnostics covering settlement transparency, standalone BESS ancillary access, statutory BESS network-tariff double-charging rules (`G1-04`), negative-price curtailment, grid queues, futures hedging liquidity (`G3-03`, **`Legacy v1/v1.5 Reference — Migrating to Gate 4 in Final Tier 1 Table (No Double Counting)`**), GoO/EECS functionality, BESS pipelines, 2030 NECP targets, PICASSO/MARI integration, and enacted 2027–2035 market-design reforms.
* **Explicit Gate 1 vs. Gate 5 BESS Tariff Separation:** **`G1-04`** (Gate 1) evaluates statutory/regulatory network-tariff and double-charging rules (including conditional waivers such as `EnWG §118(6)`, ARERA `109/2021`, ACM `TDTR`). **Gate 5's new commercial test (`§7.1`)** evaluates the resulting quantitative BESS grid-fee burden **relative to `SE3 = 1.0×`**. Statutory exemption from return-to-grid energy charges does not automatically imply zero total network fees.

### 2.3 Single-Gate Verdict Rules & Hard KO Boundaries

| Gate Verdict | Controlling Rule (`Legacy v1 / v1.5` & `Revised Draft`) |
| :---: | :--- |
| **`FAIL`** | A pre-defined hard-KO condition is confirmed by sufficient primary evidence (never assumed). |
| **`CONDITIONAL`** | No confirmed hard KO, **but** at least one Mandatory item is `ND` or scores `0`, Mandatory verification is incomplete, **or** a material unresolved issue prevents a full pass *(see M&V Ruling Items `R-01` & `R-02` in §8)*. |
| **`PASS`** | No confirmed hard KO; every Mandatory item has `Verified` evidence and scores $\ge 1$; and material non-mandatory issues are explained or reasonably mitigated. |

* **Hard KO Boundary (`Gate 1`):**
  * Candidate hard KOs exist **only in Gate 1** (`G1-01` and `G1-07`), and a KO is triggered **only** if primary evidence proves that **both** direct market entry **and** realistic local-partner/sleeved routes are legally or operationally infeasible. This aligns with Flower's 23 Nov observation that standard market-access friction is rarely an absolute deal-breaker where partner routes exist.
  * `G1-03` (Standalone BESS Ancillary Access) is **not** a baseline Mandatory item; it becomes a KO question only if Flower formally confirms that standalone BESS ancillary-service revenue is essential to the business case *and* both direct and aggregator routes are barred.
  * **No independent hard KO** is assigned to Gate 3 or Gate 5 on demand scale (`G3-01 = 0` in `LT` -> `CONDITIONAL`, not `FAIL`). Candidate Gate 3/4/5 deal-breaker screens introduced under Revised Task Briefs (`§7.1`) remain **`Proposed / Pending M&V Approval`**.

### 2.4 Draft Five-Gate Tier 1 Combining Rule (`G1–G5`) `[Proposed / Pending M&V Approval]`

*(Replaces the `Legacy / Historical` `v1.5` four-gate `G1/G2/G3/G5` draft table; see `R-07` in `§8`.)*

| Five-Gate Outcome Combination (`G1`, `G2`, `G3`, `G4`, `G5`) | Proposed Overall Tier 1 Verdict | Governance Status |
| :--- | :---: | :--- |
| Any single gate equals **`FAIL`** | **`FAIL`** | `Proposed — Pending M&V Sign-off (1 Dec)` |
| No **`FAIL`**, and at least one gate equals **`CONDITIONAL`** | **`CONDITIONAL`** | `Proposed — Pending M&V Sign-off (1 Dec)` |
| All five gates equal **`PASS`** | **`PASS`** | `Proposed — Pending M&V Sign-off (1 Dec)` |
| Any required Gate remains **`Pending`** (e.g., `Gate 2` / `Gate 4` awaiting `C&D` & `M&V` delivery) | **`PENDING`** | `Proposed — Pending M&V Sign-off (1 Dec)` |

* **`SE3` Benchmark Rule & `DE-LU` Sanity Check (`[Proposed / Pending Approval]`):**
  * **`SE3` Benchmark Rule:** `SE3` is the reference market and **must pass all five Gates (`G1–G5`)**. If `SE3` fails any proposed threshold or rule, the rule/threshold itself must be reviewed and recalibrated rather than eliminating `SE3`.
  * **`DE-LU` Sanity Check:** `DE-LU` serves as the continental core sanity check to verify that commercial thresholds behave sensibly on Europe's deepest market.
* **Gate 4 Formal Tier 1 Scope (vs. Tier 2 Tail Metrics):**
  * **Tier 1 (`Gate 4`):** **Futures Liquidity Deal-Breaker**, benchmarked against `SE3` as the relative floor by **Monthly / Quarterly / Yearly (`M/Q/Y`)** tenors (`§7.1`). **Futures price-curve modelling is explicitly deferred until the `11 Dec` Sweden Study Visit.**
  * **Tier 2 (`Non-Tier 1`):** Portfolio risk metrics **`EV` and `ES95`** belong to **Tier 2**, not Tier 1 Gate 4 pass/fail screening.
* **Transitional Boundary (`Legacy v1.5` vs. `Five-Gate Tier 1`):**
  * Until `C&D` delivers harmonized Gate 2 (`Recent` + `Historical` + `2022 Crisis Switch`) and harmonized Gate 4 (`M/Q/Y` comparable liquidity) on `30 Nov` / `7 Dec` and `M&V` approves final thresholds, Deliverable 2's master matrix (`Part A.1`) separates **`Legacy v1.5 Status (G1/G3/G5 only)`** `[Legacy / Historical]` from **`Proposed Five-Gate Tier 1 Status (Pending G2/G4/C&D/M&V)`** and keeps overall Tier 1 status strictly **`PENDING`** whenever any required Gate remains pending (never promoted prematurely to `PASS` or `CONDITIONAL`).

---

## 3. Detailed 16-Check Scoring Anchors (`Legacy v1 / v1.5` Baseline Mapping)

### 3.1 Gate 1 — Market Access & Regulatory Feasibility

| Check ID | Mandatory? | Evaluation Question | Scoring Anchor (`2 / 1 / 0 / ND`) |
| :---: | :---: | :--- | :--- |
| **`G1-01`** | **Yes** | BRP Registration & Wholesale Market Access | **`2`:** Foreign entity can use a documented standard BRP route without a local generation licence. **`1`:** A foreign-entity or partner route is identified, but eligibility, onboarding, collateral, or direct-vs-partner allocation remains conditional or incomplete. **`0`:** Primary evidence confirms both direct and realistic third-party BRP routes are unavailable (Hard KO candidate). **`ND`:** Foreign-entity eligibility or partner route is not established. |
| **`G1-02`** | No | Imbalance Settlement Granularity & Transparency | **`2`:** 15-minute ISP is live and imbalance prices/settlement data are transparently published. **`1`:** 15-minute transition is incomplete, or pricing/data-publication limitations create manageable exposure. **`0`:** Opaque or punitive rules prevent reliable imbalance-risk modelling. **`ND`:** ISP or settlement transparency cannot be verified. |
| **`G1-03`** | No | Standalone BESS Ancillary Services Access | **`2`:** Standalone BESS can qualify directly or through an aggregator for the relevant FCR/aFRR/mFRR products under clear rules *(system-wide absence of FCR for all technologies, as in `ES`, is not a BESS barrier — confirm under M&V Ruling `R-06`)*. **`1`:** Access is limited by product, duration, minimum size, testing, or partner requirements. **`0`:** Standalone BESS is confirmed legally barred from relevant reserve services. **`ND`:** BESS-specific eligibility or prequalification evidence is missing. |
| **`G1-04`** | No | BESS Network Tariffs & Double-Charging Treatment *(Regulatory Rule)* | **`2`:** Applicable national rules provide a clear exemption or tariff treatment avoiding material double network charges for the relevant standalone BESS configuration. **`1`:** Relief is partial, conditional (e.g., flexible-access permits, size thresholds, TDTR contracts), time-limited, or varies by voltage/network level. **`0`:** Full, unrecoverable double network charges are confirmed for the relevant configuration. **`ND`:** National law and NRA/TSO/DSO tariff decisions have not been checked. *(Distinct from Gate 5 relative commercial fee multiplier `§7.1`.)* |
| **`G1-05`** | No | Negative Price Curtailment & Dispatch Freedom | **`2`:** Contractual negative-price protection and economic curtailment/dispatch are permitted without a material legal restriction. **`1`:** Permitted but subject to redispatch (`Redispatch 2.0`), central dispatch, grid-code, or operational coordination constraints. **`0`:** A confirmed legal rule prevents economic curtailment or overrides bilateral negative-price mechanisms. **`ND`:** Contractual and market dispatch rules are not established. |
| **`G1-06`** | No | Grid Connection Access & Queue Transparency | **`2`:** Transparent connection process and credible firm/flexible capacity route are evidenced for relevant locations. **`1`:** Structural congestion, long queues, or non-firm/flexible connection conditions exist, but location-specific routes remain. **`0`:** A nationwide connection moratorium/freeze blocks relevant new connections. **`ND`:** No usable queue or capacity evidence at the relevant location. |
| **`G1-07`** | **Yes** | Corporate PPA & Baseload Contracting Legal Feasibility | **`2`:** Both relevant physical/sleeved and financial/virtual PPA structures have a workable legal and delivery route. **`1`:** At least one relevant structure is workable, but requires a retailer/BRP sleeve, local licensing adaptation, or other material condition. **`0`:** All commercially relevant structures required by Flower are confirmed prohibited or infeasible (Hard KO candidate). **`ND`:** National contracting rules or delivery routes have not been verified. |

* **EU Legal Caution (Mandatory Compliance):** Never cite EU-level directives as blanket standalone-BESS network tariff exemptions. Directive (EU) 2019/944 Art. 36 governs DSO storage ownership; Art. 15(5)(b) covers specific active-customer cases; Regulation (EU) 2019/943 Art. 18(1) sets general tariff principles without automatically exempting BESS. Always verify national statutes and NRA/TSO/DSO tariff decisions.

### 3.2 Gate 3 — Commercial Opportunity

| Check ID | Mandatory? | Evaluation Question | Scoring Anchor (`2 / 1 / 0 / ND`) |
| :---: | :---: | :--- | :--- |
| **`G3-01`** | **Yes** | Industrial & Commercial / Non-Residential Electricity Demand Scale | **`2`:** Above $80\text{ TWh/yr}$. **`1`:** $20\text{--}80\text{ TWh/yr}$. **`0`:** Below $20\text{ TWh/yr}$ *(triggers `CONDITIONAL`, NOT hard KO)*. **`ND`:** No comparable demand value is available. Transitional anchors (`[Working Screening Anchor — Pending Flower Minimum Ticket Size]` & `§7.1`). |
| **`G3-02`** | **Yes** | Corporate PPA Activity & Buyer Appetite *(Onshore Wind vs. Solar Separated)* | **`2`:** Repeated, material, publicly documented corporate PPA activity over the review window. **`1`:** Some activity is documented, but is limited, concentrated, or less transparent. **`0`:** Reliable evidence confirms negligible activity or a material barrier to corporate PPAs. **`ND`:** Public evidence cannot reliably distinguish corporate from utility PPAs or is too incomplete. *(All deals must be tagged by **Onshore Wind vs. Solar PV**; see `R-08`.)* |
| **`G3-03`** *(Legacy)* | No | Baseload Futures & Forward Hedging Liquidity **`[Legacy v1/v1.5 Reference — Migrating to Gate 4 in Final Tier 1 Table (No Double Counting)]`** | **`2`:** Actual trading evidence supports usable liquidity across relevant tenors (volume, open interest, and/or bid-ask quotes; tenor concentration noted as caveat). **`1`:** Contracts exist but liquidity, tenors, or trading evidence are limited. **`0`:** Reliable evidence confirms no usable forward market or negligible liquidity. **`ND`:** Trading data are unavailable. **A listed contract alone is never proof of liquidity.** *(Retained in audited Part B only as `Legacy v1/v1.5 Reference`; evaluated exclusively under Gate 4 in the final Tier 1 five-gate matrix without double counting.)* |
| **`G3-04`** | No | GoO / EECS Market Functionality | **`2`:** Issuing body and EECS Electricity Scheme membership confirmed, AIB Hub connection active, and cross-border transfers evidenced. **`1`:** National registry exists, but AIB Hub connection or cross-border EECS transfer is unverified or absent (e.g., `PL` at year-end 2025). **`0`:** Formal restriction prevents issuance or transfer. **`ND`:** Scheme membership, Hub connection, or transfer evidence is missing. |

* **`G3-01` Dual-Proxy Standard (Live Eurostat `nrg_bal_c`, 2024, SIEC `E7000`):**
  1. **`Legacy v1` Scoring Metric (`I&C TAM Proxy`):** `FC_IND_E + FC_OTH_CP_E` (Industry + Commercial & Public Services). Evaluated against the provisional $20 / 80\text{ TWh}$ working bands. Note that `FC_OTH_CP_E` includes public services, so this is a TAM proxy rather than pure private B2B demand.
  2. **Revised / Flower `Non-Residential Proxy` (`P-G3-01`, `§7.1`):** `FC_E - FC_OTH_HH_E` (Total Final Electricity Consumption minus Residential/Household consumption, benchmarked against `SE3 = 82.07 TWh`). Reported alongside `v1` I&C in every country's Section 3 Add-on and Part A.2.
  3. **Explicit Non-Substitution Boundary:** Deliverable 2 `Part B` existing `G3-01` scores remain strictly anchored on the **`Legacy I&C Proxy` (`FC_IND_E + FC_OTH_CP_E`)**, which is why **`SE3` (`75.58 TWh`) and `NL` (`70.65 TWh`) both score `1`** (`20–80 TWh` band). **`Flower Broad Non-Residential Proxy` (`FC_E - FC_OTH_HH_E`; `SE3 = 82.07 TWh`, `NL = 84.00 TWh`)** is an independent proposed calibration metric and **does NOT replace the legacy `G3-01` scoring baseline unless formally approved by `M&V`**.
* **Gate 2 & Gate 4 Non-Scoring Boundary:** Gate 3 must never re-score Gate 2 wholesale economics (DA mean prices, hourly SD, negative-price time, onshore wind/solar capture rates, or 2h/4h spreads) or double-count Gate 4 futures liquidity once `G3-03` migrates to Gate 4. Cite `gate2_screen_2026-11-15.csv` strictly as descriptive context.

### 3.3 Gate 5 — Scalability & Market Development

| Check ID | Mandatory? | Evaluation Question | Scoring Anchor (`2 / 1 / 0 / ND`) |
| :---: | :---: | :--- | :--- |
| **`G5-01`** | **Yes** | Onshore Wind & Solar Capacity Trajectory *(Onshore Wind Shown Separately)* | **`2`:** Relevant-zone onshore wind and solar capacity/generation show a sustained, credible growth trajectory. **`1`:** Growth is positive but uneven, concentrated in one technology/zone, or constrained by credible delivery risks. **`0`:** Official data confirm no material trajectory or sustained decline. **`ND`:** Comparable zone-level time series are missing. *(Offshore wind strictly excluded; **Onshore Wind build-out must be shown separately** so Solar growth does not mask wind deceleration — see `R-08`.)* |
| **`G5-02`** | No | BESS Installed Capacity & Credible Pipeline | **`2`:** Official evidence shows material commissioned BESS capacity plus a credible under-construction/permitted/contracted pipeline. **`1`:** Some commissioned capacity or credible pipeline exists, but coverage, merchant availability, or stage disaggregation is limited. **`0`:** Adequate official registry confirms no material capacity or pipeline. **`ND`:** No reliable registry or project-status data. |
| **`G5-03`** | No | 2030 NECP Renewable & Storage Targets | **`2`:** Quantified onshore-renewable and storage targets are supported by credible enacted policies and visible delivery progress. **`1`:** Targets exist, but progress, implementation, or delivery credibility is mixed. **`0`:** Official evidence shows material delivery failure or contradictory policy direction. **`ND`:** Final updated NECP and progress evidence have not been reviewed. |
| **`G5-04`** | No | PICASSO / MARI Balancing Integration | **`2`:** Relevant TSO is operationally live on **both** PICASSO (aFRR) and MARI (mFRR). **`1`:** Operational on one platform, or one/both are in confirmed phased implementation/future scheduled accession. **`0`:** Integrated into neither with no credible path. **`ND`:** TSO operational status not verified. **Future scheduled dates must never be scored as live.** |
| **`G5-05`** | No | 2027–2035 Enacted Market-Design Reforms & Long-Term Scalability | **`2`:** Enacted legislation or formal TSO/NRA mechanisms clearly improve access, flexibility, BESS bankability, or scalable deployment. **`1`:** Formal measures exist but are phased, delayed, narrow, or uncertain in effect. **`0`:** Enacted restrictions materially constrain scalability. **`ND`:** Only speculative announcements or no usable forward evidence. |

* **Gate 5 Evidence Discipline:**
  * **Strict Onshore Wind & Solar Separation (Offshore Excluded):** Exclude offshore wind installed capacity, generation, and 2030 targets everywhere (deducting `~30 MW` Vänern offshore in `SE3`, `3 GW` target in `ES`, `30 MW` Taranto + `2.1 GW` target in `IT`, and `1.4 GW` target in `LT`; label `[Scope Exclusion: offshore wind excluded]`). Present **Onshore Wind** capacity/generation trajectories separately from **Solar PV** (`R-08`).
  * **New Gate 5 Commercial BESS Grid-Fee Test (`§7.1`):** Evaluated separately from `G1-04` regulatory double-charging rules using the proposed `<3×` / `3–10×` / `>10× SE3` bands (`[Proposed / Pending Approval]`) once Flower supplies reference BESS asset specifications.
  * **Strict BESS Stage & Technology Separation:** Always separate **commissioned/operating**, **under construction**, and **permitted/approved/contracted** capacity; never count grid-connection applications as pipeline. Always exclude **pumped hydro** from BESS stock, and never mechanically subtract an ENTSO-E pumped-hydro snapshot from a different national storage register (e.g., Poland URE vs. ENTSO-E). Missing ENTSO-E B25 rows equal `ND`, never zero.
  * **Boundary with Gate 1:** Current BRP onboarding, active connection queues, and statutory tariff eligibility remain in Gate 1; Gate 5 (`G5-05` & relative BESS fee screen) covers enacted forward-looking reforms and commercial scalability.

---

## 4. Geographic Resolution & Country-Specific Operational Rules

| Market / Topic | Geographic Level | Mandatory Analytical Treatment |
| :--- | :--- | :--- |
| **Regulation & Legal Access (`G1-01`, `G1-07`)** | National (sovereign jurisdiction) | Score at national legal level. For `SE3`, apply Swedish law; for `DE-LU`, verify **Germany and Luxembourg separately**. |
| **Wholesale Prices & Gate 2 / Gate 4 Modelling** | Bidding zone | Use exact bidding-zone series (`SE3`, `NL`, `DE-LU`, `ES`, `IT` 7 zones, `PL`, `LT`; `13 zones` in `C&D` Gate 2/4 modelling strictly **Onshore Wind only**). Never substitute Swedish national prices for `SE3`. |
| **`SE3` Benchmark Definition** | Bidding zone (`SE3`) + National proxies | Describe `SE3` strictly as a **nuclear-dominant southern Swedish bidding zone with significant hydropower inflows and growing onshore wind** (*never* hydro-dominant). Label Swedish Eurostat demand, PPA, and GoO figures explicitly as **`National Proxy for SE3`**. |
| **Netherlands (`NL`)** | Single national bidding zone (`1:1`) | National regulatory, Eurostat, and ENTSO-E series align `1:1`. Note that ENTSO-E solar generation (`0.50 TWh`) severely under-reports NL distributed PV (`29.3 GW`); use national CBS generation for any supply-side PPA denominator. |
| **Germany–Luxembourg (`DE-LU`)** | Shared bidding zone, **two sovereign jurisdictions** | Primary scorecard reflects Germany + shared `DE-LU` balancing, **mandatory** accompanied by **Sub-Table 2.1 (`LU` Sovereign Verification)** and a dedicated **7-column `LU` Source Map**. Never blend German `EnWG §118(6)` waivers with Creos LU 2026 tariffs. Combine `DE + LU` Eurostat 2024 demand (`322.35 TWh` I&C / `344.67 TWh` Non-Res). |
| **Spain (`ES`)** | Single peninsular bidding zone | National Eurostat demand and GoOs include Balearic/Canary islands; label as national figures. Note that Spain has no FCR market for any technology (`G1-03`, `R-06`), and its 2025 annual CSV wind capture (`96.5%`) vs. KYOS monthly (`<0.90`) is flagged for `C&D` recalculation (`R-09`). |
| **Italy (`IT`)** | **One national scorecard** + embedded 7-zone scan | Score national law once. Display zone-sensitive metrics (`NORD`, `CNOR`, `CSUD`, `SUD`, `CALA`, `SICI`, `SARD`) **zone by zone and NEVER average nationally**. Retain the `IT-CSUD` 2025 wind **`91.51% < 98%` invalid coverage flag**. Note imbalance settlement operates by **macrozone** (`TIDE` Art. 21.4, `R-06`). |
| **Poland (`PL`)** | Single national market | Maintain strict separation between URE's combined storage register (`1,759.93 MW` incl. pumped hydro) and ENTSO-E's pumped-hydro snapshot (`1,524.77 MW`); do not derive BESS by mechanical subtraction. Flag that all 3 cited `G3-02` cPPAs are Solar PV (`R-08`). |
| **Lithuania (`LT`)** | Single national market (`EE` & `LV` excluded) | Produce **one Lithuania scorecard only**. Reuse Baltic regional rules only where operationally applicable to Lithuania and backed by LT sources (Litgrid, VERT). Explicitly separate TSO/isolated-operation reserves (Energy Cells `200 MW`) from merchant BESS and flag Litgrid's `1,999 MW` vs. `2,099 MW` component-sum discrepancy. |
| **KYOS vs. ENTSO-E Capture Rates** | Asset/park vs. bidding-zone | Keep Coding & Data's bidding-zone ENTSO-E calculations separate from KYOS reference curves (used as Flower's sanity check on 23 Nov); explain basis differences without forcing artificial numerical equality (`R-09`). |

---

## 5. Standardized Deliverable Schemas, Evidence Hygiene & Unit Discipline

### 5.1 Standardized 5-Section Country Structure (GitHub Flavored Markdown)

Every country in Deliverable 2 Part B (`pw04_mr_01_seven_market_consolidated_scorecards_v1_5.md`) preserves this audited `v1.5` 5-section layout using standard GFM pipe tables (`|`):

1. **Header Metadata Block:** `Owner`, `Role`, `Cut-off`, `Gate Verdicts (v1.5)`, `Gate 2 Context: Descriptive Only (Non-Scored)`, and **`Legacy / Historical` `MKT Screening Status (G1/G3/G5 only)`** *(Note: Deliverable 2 `Part A.1` carries the upgraded Five-Gate Tier 1 readiness matrix `[Pending G2/G4/C&D/M&V]`)*.
2. **Section 1 — One-Page Country Guide Summary:** Exactly 5 structured bullets (`Market Profile & Geographic Scope`, `Entry & Regulatory Feasibility (Gate 1)`, `Commercial Opportunity & Gate 2 Economic Context (Gate 3)`, `Scalability & Market Development (Gate 5)`, `Key Watch-Items for Flower & M&V`).
3. **Section 2 — 16-Check Traceable Scorecard (9 Columns):**
   `Check ID | Evaluation Question | Score | Evidence & Metric | Source URL | Date Published | Date Checked | Evidence Type | Evidence Status`
   *(Plus Sub-Table 2.1 for `DE-LU` Luxembourg sovereign verification.)*
4. **Section 3 — Flower Calibration Add-on (4 Columns, 5 Rows):** `Legacy v1.5` non-scoring context benchmarked against `SE3`, feeding the proposed `§7.1` Gate 3 / Gate 4 / Gate 5 rules.
5. **Section 4 — Country Source Map (7 Columns):**
   `Source Category | Authority / Publisher | Document / Dataset Title | Direct URL | Date Published | Date Checked | Notes / Geographic Scope`
   *(Listing all primary supporting URLs referenced in Section 2, not a single truncated URL per category.)*
6. **Section 5 — Concise `v1 -> v1.5` Changes Table (4 Columns):**
   `Check ID | v1 Score | v1.5 Score | Key Evidence Upgrade & Source`

### 5.2 Controlled Vocabularies & Click-Check Verification Standard

* **Allowed `Evidence Type` Values (Aligned with Flower 23 Nov Transparency Rule):**
  * `Reported Fact` — Directly published regulatory text, TSO/NRA register, exchange volume report, or dated deal announcement.
  * `Derived Proxy` — Standardised statistical proxy constructed from official data (e.g., Eurostat `FC_IND_E + FC_OTH_CP_E` or `FC_E - FC_OTH_HH_E`, or regional-to-zone generation proxies).
  * `Educated Assumption` — Transparent analytical estimate used where primary public data are unavailable (explicitly endorsed by Flower on 23 Nov, *only* when clearly flagged and explained).
  * `N/A — no evaluable evidence` — Used when no verifiable source exists (`ND`).
* **Allowed `Evidence Status` Values:**
  * `Verified` — Specific primary production URL has been **manually click-checked** and directly proves the exact claim/metric.
  * `Partially Verified` — Generic landing page, secondary press report, approximate range, or **new URL not yet manually click-checked**.
  * `Open Retrieval` — Specific source or data split still pending retrieval.
  * `No Evidence Found` — Exhaustive search confirmed absence of public evidence.
  * `Carry-forward` — Unchanged `v1` entry carried forward pending refresh.

> **Strict Click-Check Rule:** No row may be marked `Verified` if its supporting URL remains on an unverified click-check list. All AI drafting reminders (e.g., *"New URLs to click-check before sending"*, *"Open verification items"*) must be resolved or transferred to the formal governance register (`§8`) before external submission.

### 5.3 Strict Energy Unit Identity & Eurostat Reproducibility Protocol

* **Mandatory Unit Identity:**
$$1\text{ TWh} = 3,600\text{ TJ} = 3.6\text{ PJ} = 1,000\text{ GWh}$$
  * $\text{TJ} \rightarrow \text{TWh}$: divide by $3,600$
  * $\text{PJ} \rightarrow \text{TWh}$: divide by $3.6$
  * $\text{GWh} \rightarrow \text{TWh}$: divide by $1,000$
* **Eurostat `nrg_bal_c` Reproducibility Standard:**
  * **Query Parameters:** `dataset=nrg_bal_c`, `freq=A`, `siec=E7000`, `time=2024`, `unit=GWH` & `TJ`, `nrg_bal=FC_E,FC_IND_E,FC_OTH_CP_E,FC_OTH_HH_E`, `geo=SE,NL,DE,LU,ES,IT,PL,LT`, `flags=none`, verified $0.000000\text{ TWh}$ discrepancy between $\text{GWh}/1,000$ and $\text{TJ}/3,600$.
  * **Timestamp Discipline:** Always distinguish **Data last update (`2026-06-02`)** from **Metadata/structure update (`2026-08-27`)** and **Date Checked (`2026-11-25`/`26`)**.
  * **Companion Data Attachments:** Full unrounded `GWH`/`TJ` cells across all 8 geographies reside in `03_Data_and_Scripts/eurostat_2024_8markets.csv`, accompanied in the delivery directory by `03_Data_and_Scripts/gate2_screen_2026-11-15.csv`.

---

## 6. Streamlit Dashboard Ingestion Schema (MKT <-> Coding & Data Interface)

Per Flower's 23 Nov directive (*"look into all these different tests within one gate independently so that we see which ones fail or pass... and also a link to the source so we can trace it back in the dashboard"*), Deliverable 2 is structured to map cleanly into a flat relational table (`mkt_scorecards_v1_5.csv` / JSON) for Streamlit ingestion:

| Field Name | Data Type | Allowed Values / Format | Dashboard Display Role |
| :--- | :--- | :--- | :--- |
| `market_code` | `string` | `SE3`, `NL`, `DE-LU`, `ES`, `IT`, `PL`, `LT` | Primary country/zone filter (`SE3` pinned as benchmark). |
| `gate_id` | `string` | `Gate 1`, `Gate 2`, `Gate 3`, `Gate 4`, `Gate 5` | Section grouping tab across all five Tier 1 Gates (`G3-03` maps to `Gate 4` in final Tier 1 view without double counting). |
| `check_id` | `string` | `G1-01`...`G5-05`, Proposed Test IDs (`P-G3-01`, `P-G3-02a`, `P-G3-02b`, `P-G4-01`, `P-G5-01`), & `C&D` Gate 2/4 metric IDs (`G2-*`, `G4-*`) | Row identifier covering 16 audited MKT checks, proposed `§7.1` tests, and `C&D` Gate 2/4 metrics. |
| `is_mandatory` | `boolean` | `true` / `false` | Visual badge highlighting the 5 Layer-1 Mandatory checks. |
| `score_v1` | `string` | `2`, `1`, `0`, `ND` | Baseline comparison / audit trail. |
| `score_v1_5` | `string` | `2`, `1`, `0`, `ND` | Active check-level numeric/ND badge (`Green=2`, `Amber=1`, `Red=0`, `Grey=ND`). |
| `test_verdict` | `enum` | `PASS` / `CONDITIONAL` / `FAIL` / `PENDING` / `N/A` | Independent check/test-level verdict required by Flower; **never mechanically auto-mapped from `2 / 1 / 0 / ND`**. |
| `evidence_summary` | `string` | Concise text (with scope & caveats) | Expandable tooltip / detail drawer. |
| `source_urls` | `array<url>` (JSON) / `string` (CSV) | Standard JSON array of HTTPS URLs; serialized with `; ` delimiter **only** in flat CSV export | Clickable hyperlinked source chips (`TSO`/`NRA`/`Official`). |
| `date_published` | `string` | `YYYY-MM-DD` or `YYYY` | Recency metadata. |
| `date_checked` | `date` | `YYYY-MM-DD` | Audit freshness stamp. |
| `evidence_type` | `enum` | `Reported Fact` / `Derived Proxy` / `Educated Assumption` / `N/A — no evaluable evidence` | **Mandatory Flower trust pill** distinguishing facts from assumptions. |
| `evidence_status` | `enum` | `Verified` / `Partially Verified` / `Open Retrieval` / `No Evidence Found` / `Carry-forward` | Verification confidence indicator. |
| `gate_verdict_v1_5` | `enum` | `PASS` / `CONDITIONAL` / `FAIL` / `PENDING` | Gate-level header card. |
| `legacy_mkt_status_v1_5` | `enum` | `PASS` / `CONDITIONAL` / `FAIL` | Audited **`Legacy v1.5 (G1/G3/G5 only)`** country summary badge. |
| `proposed_tier1_status` | `enum` | `PASS` / `CONDITIONAL` / `FAIL` / `PENDING` | Five-Gate Tier 1 summary status (must stay **`PENDING`** while any required Gate awaits `C&D` / `M&V`). |
| `mv_ruling_flag` | `string` | `None` or Ruling ID (`R-01` ... `R-09`) | Flags open governance items pending M&V adjudication. |

* **Score Parsing Rule for Ingestion:** Inline upgrade notations in Deliverable 2 scorecards (e.g., `2 (v1: ND)` or `2 (v1: 1)`) must be parsed into separate pure scalar fields (`score_v1_5 = "2"` and `score_v1 = "ND"` or `"1"`) when populating `mkt_scorecards_v1_5.csv` / JSON; **never** write parenthetical composite strings directly into `score_v1_5`.

---

## 7. Proposed Gate 3 / Gate 5 Thresholds & Gate 2 / Gate 4 Alignment `[Proposed for M&V Review — Pending Approval]`

Captured from the 23 November 2026 Flower–SELECT meeting (`Catarina Almeida` & `Jorge`) and formalized per the *iPoY PW04 Task Briefs (revised)* (25 Nov 2026) as `MKT`'s `Tue 1 Dec` submission to `M&V`. **All quantitative thresholds below are `Proposed for M&V Review — Pending Approval`; none alters audited `v1.5` Part B scores without M&V sign-off.**

### 7.1 Proposed Thresholds for New Gate 3 & Gate 5 Tests (and Gate 4 Cross-Team Interface) `[Proposed for M&V Review — Pending Approval]`

| Proposed Test ID | Gate | Scoring Status | Data Owner | Approval Status |
| :---: | :---: | :--- | :--- | :--- |
| **`P-G3-01`** | **Gate 3** | Proposed Calibration Metric (`Non-Scoring in v1.5 Part B`) | `MKT` (Eurostat 2024 `nrg_bal_c`) | `Proposed — Pending M&V Approval (1 Dec)` |
| **`P-G3-02a`** | **Gate 3** | Proposed Supply-Side Test (`Non-Scoring in v1.5 Part B`) | `MKT` (Named Deals + ENTSO-E/CBS Gen) | `Proposed — Pending M&V Approval (1 Dec)` |
| **`P-G3-02b`** | **Gate 3** | Proposed Demand-Side Test (`Non-Scoring in v1.5 Part B`) | `MKT` (Named cPPAs + Non-Res Demand) | `Proposed — Pending M&V Approval (1 Dec)` |
| **`P-G4-01`** | **Gate 4** | Proposed Tier 1 Futures Liquidity Deal-Breaker | `C&D` (`M/Q/Y` Exchange Data) & `M&V` | `Proposed — Pending C&D (30 Nov/7 Dec) & M&V` |
| **`P-G5-01`** | **Gate 5** | Proposed Commercial Screen (`Non-Scoring in v1.5 Part B`) | `MKT` (Tariff Structures) + Flower Ref. Asset | `Proposed — Pending M&V & Flower Ref. Asset` |

1. **`P-G3-01` — Gate 3 Non-Residential Demand (`FC_E - FC_OTH_HH_E`):** `[Proposed for M&V Review — Pending Approval]`
   * *Flower Rationale:* Flower does not sell Green Baseload to residential households (supplied via retailers). Isolating total electricity demand minus household consumption (`FC_E - FC_OTH_HH_E`) captures addressable non-residential load alongside `Legacy v1` I&C (`FC_IND_E + FC_OTH_CP_E`).
   * *Proposed Anchor & Transitional Bands:* Benchmarked against **`SE3` (`82.07 TWh = 1.00×`)** across all 8 geographies (`DE` and `LU` separated and summed). Retain transitional working bands **`>80 TWh` / `20–80 TWh` / `<20 TWh`**: any market `<20 TWh` (specifically `LT` at `7.56 TWh` broad non-residential / `7.24 TWh` I&C) is rated **`CONDITIONAL` (NOT hard KO)**, pending Flower confirmation of minimum viable cPPA ticket size (`§9.3`).
   * *Strict Non-Substitution Boundary vs. Legacy `G3-01`:* Audited `Part B` `G3-01` scores remain strictly anchored on **`Legacy I&C Proxy` (`FC_IND_E + FC_OTH_CP_E`)** (`SE3 = 75.58 TWh -> 1`, `NL = 70.65 TWh -> 1`); **`P-G3-01` (`FC_E - FC_OTH_HH_E`: `SE3 = 82.07 TWh`, `NL = 84.00 TWh`)** is an independent proposed calibration metric and **never overwrites `Part B` `G3-01` scores prior to formal `M&V` approval**.
2. **`P-G3-02a` & `P-G3-02b` — Gate 3 Two-Leg PPA Penetration Ratios (Supply Leg vs. Demand Leg, Onshore Wind vs. Solar Separated):** `[Proposed for M&V Review — Pending Approval]`
   * *Flower Rationale:* Green Baseload requires liquidity on **both legs**—securing renewable generation PPAs on the supply side and selling corporate `cPPAs` on the demand side, expressed as penetration percentages alongside named corporate evidence:
$$\text{Supply-Side PPA Penetration} = \frac{\text{Annual Contracted Onshore Wind (+ Separated Solar) PPA Volume (TWh)}}{\text{Annual Onshore Wind (+ Separated Solar) Generation (TWh)}}$$
$$\text{Demand-Side cPPA Penetration} = \frac{\text{Annual Contracted Corporate PPA Volume (TWh)}}{\text{Annual Non-Residential Electricity Demand (TWh)}}$$
   * *Proposed Decision Rule & Guardrails:*
     * Anchor relative evaluation on **`SE3`** first (per `§2.4`, `SE3` must pass).
     * Following Flower's intent, a candidate **Deal-Breaker** is triggered **only when** *both* negligible PPA/cPPA activity **and** weak renewable / onshore-wind build-out (`G5-01 = 0`) co-occur.
     * **Never fail (`FAIL`) a market solely because complete national contracted PPA totals are missing (`Open Retrieval`)**. Where national totals are unpublished, explicitly tagged **`Educated Assumption`** estimates are permitted if clearly separated from `Reported Fact`.
     * **Computation & Technology Guardrails:** Compute only when numerator and denominator match strictly in **year, geography, technology scope, and annual TWh**. Never divide mixed-technology GW (e.g., Pexapark totals) or mixed onshore+offshore TWh (e.g., Germany EWI $>12\text{ TWh}$) by an onshore-only generation denominator. **Separate Onshore Wind vs. Solar PV PPA evidence** (`R-08`: Solar deals cannot automatically prove onshore-wind supply maturity).
3. **`P-G5-01` — Gate 5 BESS Grid Fees Relative to `SE3` (`1.0×` Baseline):** `[Proposed for M&V Review — Pending Approval]`
   * *Scope Distinction:* Separate from `G1-04` (which checks statutory/regulatory double-charging rules). Gate 5 tests the commercial cost ratio relative to **`SE3 = 1.0×`**.
   * *Three Proposed Candidate Bands for M&V Review:*
     * **`<3× SE3`:** **`Proposed PASS`**
     * **`3–10× SE3`:** **`Proposed CONDITIONAL` / M&V & Flower calibration**
     * **`>10× SE3`:** **`Proposed potential FAIL` / Deal-breaker review**
   * *Statutory vs. Total-Fee Caveat:* **Statutory exemption from network charges on re-injected energy does NOT automatically equal zero total BESS network fees** (capacity/subscribed-power fees, connection-point fixed charges, withdrawal/injection splits, or DSO levies may still apply). Quantitative `EUR/MW-yr` ratios await Flower's standard reference BESS specification (`100 MWh / 25 MW` portfolio basis, voltage level, annual cycles, and `SE3` reference node).
4. **`P-G4-01` — Gate 4 Futures Liquidity Deal-Breaker (`Cross-Team Interface — M&V Finalizes on C&D 30 Nov Data`):** `[Proposed for M&V Review — Pending Approval]`
   * *Tier 1 Role:* Benchmarked against **`SE3` as the relative liquidity floor** across **`Monthly / Quarterly / Yearly` (`M / Q / Y`)** tenors (`Futures Price` modelling deferred to `11 Dec`; `EV`/`ES95` reside in **Tier 2**).
   * *Strict Comparability Prerequisite:* Cross-country ranking or `PASS`/`FAIL` judgement against `SE3` is permitted **only after** observation window, trading venue coverage, product definition, and `M/Q/Y` tenor split are harmonized by `C&D` and `M&V`. Where comparable `M/Q/Y` data are insufficient (e.g., `LT` volume unverified, `ES`/`IT` unmapped product splits, `PL` aggregate RTPE turnover only), classify as **`Pending / Conditional Review`**—**never auto-`FAIL`**.
5. **Transparent Labelling of `Educated Assumption`:**
   * Where verified public figures do not exist, Flower welcomes well-reasoned `Educated Assumption` estimates **only if explicitly tagged** so dashboard users never confuse assumptions with `Reported Fact`.

### 7.2 Gate 2 Dual-Score Design, 2022 Crisis Switch & Cross-Team Interface `[Proposed / Pending M&V & C&D]`

For alignment across the five-gate framework (`PW04-CD-01` & `PW04-MV-01`), Gate 2 modelling (strictly **13 bidding zones, Onshore Wind only**) and dashboard presentation must respect the following boundaries:

* **Dual-Score Split & Monthly Same-Month Comparison vs. `SE3`:** Add monthly UTC views alongside annual aggregates (since contracts settle monthly and markets can outperform `SE3` seasonally), and split Gate 2 evaluation into:
  * **Recent Score:** Captures recent market performance including completed full months of `2026`; incomplete `2026 YTD` data may be displayed in the dashboard as a separately labelled **`Partial-Year View`**, but must **never** be included in full-year `PASS`/`FAIL` verdicts.
  * **Historical Score (`2019–2025`):** Preserves multi-year capture-rate erosion and baseload trend context across `2019–2025`.
  * *Governance Boundary:* Exact lookback windows and recency weights are defined by **`M&V` (`Tue 1 Dec` rule draft)**, never invented by `MKT`.
* **2022 Energy Crisis Switch Scope Boundary:**
  * All **Gate 2 and Gate 4 time-series outputs** must be supplied in **both with-2022 and without-2022** views, explicitly recording the **impact on the `2023` Contract Year Strike** (which derives from `2022` prices). Exact exclusion rules (e.g., Feb–Dec 2022 vs. full-year 2022) are defined by `M&V`.
  * **Non-Applicability Guardrail:** The `2022 Crisis Switch` applies strictly to wholesale/futures time-series economics and **never applies mechanically** to static statutes/regulation, named PPA contract cases, or installed capacity trajectories.
* **KYOS Sanity Check & Spain 2025 Onshore Wind Capture-Rate Reconciliation (`R-09`):**
  * Coding & Data's hourly ENTSO-E capture-rate calculations must be sanity-checked against KYOS onshore-wind reference plots while preserving methodological separation (`§4`).
  * **Explicit Check Note (`ES`):** Deliverable 2's descriptive 2025 annual Gate 2 CSV snapshot reports Spain onshore-wind capture at **`96.5%` (`0.96`)**, whereas KYOS monthly cross-checks indicated **`<0.90`**; flagged under **`R-09`** for `C&D` monthly recalculation and reconciliation (`7 Dec`).

---

## 8. M&V Adjudication & Open Issues Register (`Revised PW04-MR-01` — Single Source of Truth)

To preserve teammate analytical integrity during consolidation, **no teammate's substantive scores, gate verdicts, or conservative `Evidence Status` judgments were silently overridden** in Deliverable 2 Part B. Instead, all **9 cross-market consistency, verification, scope, and cross-team dependency issues (`R-01`–`R-09`)** are consolidated here as the **single source of truth** for **`Tuesday, 1 December 2026` Internal Review** (and `7 Dec` / `11 Dec` milestones):

| Ruling ID | Markets & Checks Affected | Exact Issue / Cross-Market Inconsistency | Potential Gate Impact | Owner / Responsible Team | Next Review Milestone | Options & MKT Lead (`Xiao Wu`) Recommendation |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **`R-01`** | **`PL`** (`G3-01`, `G3-02`, `G5-01`) & **`LT`** (`G1-01`, `G1-07`, `G3-01`, `G3-02`, `G5-01`) | **Mandatory `Verified` Rule Conflict:** `§2.3` requires all Mandatory checks to be `Verified` for Gate `PASS`. However, Fersito marked **0 of 10** Mandatory checks as `Verified` (`PL G1-01` = `Open Retrieval`; remaining 9 = `Partially Verified`), creating internal contradiction (`PL` Gate 3 = `PASS`, `LT` Gate 5 = `PASS` despite `Partially Verified` Mandatory rows) and cross-country inconsistency (same live Eurostat 2024 `G3-01` & ENTSO-E `G5-01` extracts are `Verified` in `SE3`, `NL`, `DE-LU`, `ES`, `IT`). | **`PL` Gate 3** (`PASS` vs. `CONDITIONAL`) & **`LT` Gate 5** (`PASS` vs. `CONDITIONAL`) | **`M&V`** (with `MKT` / Fersito) | **`Tue 1 Dec`** Internal Review | **(A)** Calibrate identical live Eurostat/ENTSO-E rows (`G3-01`, `G5-01`) + `LT G1-07` to `Verified` to match the other 5 markets; or **(B)** Revert Gate `PASS` rule to `v1` ("evidenced $\ge 1$"). **Rec:** Option **(A)** for `G3-01`/`G5-01`, keeping open legal-route rows (`LT G1-01`, `PL G1-07`, `PL G3-02`) `Partially Verified`. |
| **`R-02`** | **`PL` Gate 5** vs. **`SE3` Gate 5**; **`LT` Gate 1** vs. **`NL` Gate 5 (`v1`)** | **Supporting-Check Downgrade Double Standard:** Benchmark `SE3` scores `1(M)/1/1/1/1` in Gate 5 (BESS approvals only; MARI/PICASSO delayed to 2027) and receives **`PASS`**. `PL` scores `2(M)/1/1/1/2` in Gate 5 (equal/higher on every check, PICASSO live, MARI planned `2 Dec 2026`) yet receives **`CONDITIONAL`**. Similarly, `LT` Gate 1 passes both Mandatory checks (`G1-01=1`, `G1-07=2`) but is **`CONDITIONAL`** due to non-mandatory `G1-05 = ND`. | **`PL` Gate 5** (`CONDITIONAL` -> `PASS`) & **`LT` Gate 1** (`CONDITIONAL` vs. `PASS`) | **`M&V`** (with `MKT` / Fersito) | **`Tue 1 Dec`** Internal Review | **(A)** Bright-line rule: Supporting Checks alone do **not** downgrade a Gate absent a KO or severe `0` $\rightarrow$ upgrade `PL` Gate 5 to `PASS` and align `LT` Gate 1; or **(B)** Codify exact discretionary downgrade triggers. **Rec:** Option **(A)** for `PL` Gate 5 (retaining BESS/MARI watch-items); confirm `LT G1-05 = ND` treatment with `M&V`. |
| **`R-03`** | **`SE3` `G5-01`** (`1`) vs. **`DE-LU` / `ES` / `IT` `G5-01`** (`2`) | **Cross-Market `G5-01` Scoring Calibration:** Verified SCB `TAB4063` shows `SE3` wind grew $+71.1\%$ (`2019–2025`, $+6.2\%$ YoY) and solar $+691.5\%$, yet `SE3` retains `G5-01 = 1` conservatively, whereas `DE-LU` ($+19.8\%$ wind) and `ES` ($+34.7\%$ wind, slowing to $+2.6\%$ YoY) score `2`. | **`SE3` / `ES` / `IT` Gate 5** `G5-01` consistency | **`M&V`** (with `MKT`) | **`Tue 1 Dec`** Internal Review | **(A)** Anchor `G5-01 = 2` on 6-yr growth $\rightarrow$ align `SE3` to `2 (v1: 1)`; or **(B)** Anchor on recent wind deceleration + permitting headwinds (`SE3` municipal vetoes; `ES`/`IT` wind slowdown) and keep `SE3 = 1` (reviewing `ES`/`IT`). **Rec:** `M&V` uniform `G5-01` anchor prior to Data Lock. |
| **`R-04`** | **`IT` `G5-04`** (`2 (v1: 1)`), **`PL` `G5-04`** (`1`), **`ES` `G1-01`/`G1-07`** (`Partially Verified`), & **`ES` `G3-02`/`G5-05` + `IT` `G1-07`/`G3-02`/`G5-01`** (`Verified`) | **Browser Verification Results (`2026-11-29`) — Terna/PSE MARI & Aida's 7 Newly Linked Rows:** *(1) Terna (`IT G5-04`):* Browser verification (`2026-11-29`) confirmed HTTP `200` on Terna's `20/11/2026` notice (`connessione-terna-piattaforma-mfrr`, start `25 Nov 2026 10:00`) and `24/11/2026` connection plan (`terna-mfrr-platform-connection-plan`, ARERA `453/2026/R/eel`): **Phase 1 (`25 Nov 2026`) is strictly phased, weekday-only, and window-restricted (`09:30–12:00`, zero `IT-NORTH` cross-border capacity, limited balancing need)** across 5 phases until `15 Jun 2027` (`UVAZ` rules `1 Jul 2027`). *(2) PSE (`PL G5-04`):* Browser verification (`2026-11-29`) confirmed HTTP `200` PDF download (`726,374` bytes, `9 Apr 2026`); Slide 24 shows `02.12.2026 Planowana data przyłączenia`. *(3) Aida's 7 `ES`/`IT` Newly Linked Entries (`15` unique URLs click-checked `2026-11-29` (`13` confirmed HTTP `200`; `2` failed), resolving `§5.2` conflict):* **5 entries confirmed `HTTP 200` and directly supporting claims (`Verified` retained, checked `2026-11-29`):** `ES G3-02` (`pveurope.eu`, `iberdrola.com` Renfe & Amazon), `ES G5-05` (`boe.es` RDL 7/2026 Art. 11 — noting *Disposición transitoria sexta* separately subjects unadapted storage demand permits after 3 months — `jonesday.com`, `ree.es` guide), `IT G1-07` (`edison.it`, `prysmian.com`, `gme.mercatoelettrico.org`), `IT G3-02` (`pveurope.eu`, `edison.it`, `prysmian.com`), and `IT G5-01` (`italia-informa.com` Terna `16 Jan 2025`, `rinnovabili.it` Terna Dec `2025` monthly report). **2 entries downgraded `Verified -> Partially Verified` (scores & URLs untouched):** `ES G1-01` (`PO_14_2` & MITECO `comercializadores` = `200`, **but 3rd URL `ignis.es/en/?p=10338` returned `HTTP 404`**) and `ES G1-07` (both Iberdrola PPAs = `200`, **but 3rd URL `dlapiperintelligence.com/.../handbook.pdf?c=ES` redirected to login-gated portal `intelligence.dlapiper.com/corporateppa/` without delivering a Spain PDF**). | **`IT` `G5-04`** (`2 (v1: 1)` vs. revert to `1`); **`ES` `G1-01`/`G1-07`** `Partially Verified` Mandatory status (`R-01` interface); **`PL` `G5-04`** post-`2 Dec` update | **`MKT`** & **`M&V`** | **`Tue 1 Dec`** (`IT G5-04` & `ES` `G1-01`/`G1-07`) & **Post-`2 Dec`** (`PL`) | **Browser verification completed `2026-11-29`:** (1) `ES G3-02`, `ES G5-05`, `IT G1-07`, `IT G3-02`, and `IT G5-01` are now click-verified `Verified` (`2026-11-29`). (2) `ES G1-01` & `ES G1-07` downgraded solely in `Evidence Status` to `Partially Verified` (no score edits) pending replacement of the broken IGNIS `404` & login-gated DLA Piper secondary links. ES Gate 1 PASS remains a preserved Legacy v1.5 verdict (and B.4 legacy summary/change-log prose reflects pre-29 Nov status); following the 29 Nov downgrade of G1-01 and G1-07 to Partially Verified, its Mandatory verification condition under §2.3 is unresolved and requires M&V adjudication before any current Gate 1 PASS is reaffirmed. (3) Because Terna's `25 Nov` MARI access is **confirmed phased and window-restricted**, `M&V` is requested on `1 Dec` to rule on reverting `IT G5-04` to `1` under `§3.3 G5-04` (*phased = 1*). |
| **`R-05`** | **`LT` `G3-02`** (`2`) | **TSO Procurement vs. Corporate Offtaker Definition:** `LT G3-02 = 2` cites three transactions, of which **two** (`160 GWh/yr` physical and `100 GWh/yr` financial) have state-owned TSO **Litgrid** as buyer, leaving only one private industrial buyer (*Akmenės Cementas*). | **`LT` Gate 3** (`G3-02` `2` vs. `1`) | **`M&V`** & **Flower** | **`Tue 1 Dec`** & **`Wed 2 Dec` / `Mon 7 Dec`** | **(A)** Retain `LT G3-02 = 2` with explicit TSO-buyer caveat; or **(B)** Re-calibrate `LT G3-02` to `1` (limited private corporate depth). **Rec:** Escalate to `M&V` & Flower (`2 Dec` / `7 Dec`) on whether TSO renewable procurement qualifies as `G3-02` corporate appetite. |
| **`R-06`** | **`ES` `G1-03`** (`2`) & **`IT` `G1-02`** (`2`) | **Market-Design Edge Cases:** (1) Spain has **no FCR market** for any technology (`ES G1-03 = 2`); (2) Italy settles imbalances by **macrozone** rather than bidding zone (`IT G1-02 = 2`). Neither nuance was codified in `v1`. | **`ES` Gate 1** & **`IT` Gate 1** (`G1-03`/`G1-02` scoring precedent) | **`M&V`** | **`Tue 1 Dec`** Internal Review | Formally codify both standing operational interpretations (system-wide absence of FCR $\neq$ BESS barrier; macrozone settlement documented as operational caveat without penalising 15-min ISP score). **Rec:** Approve both conventions. |
| **`R-07`** | **All 7 Markets** (`Part A.1`, `§2.4`, `§7`) | **Five-Gate Combining Rule, Gate 3/5 Proposed Thresholds, Gate 2/4 Rules & Revised Schedule:** Formal sign-off required on the **Five-Gate Tier 1 Combining Rule (`§2.4`)**, `SE3` benchmark rule, `§7.1` proposed Gate 3/5 thresholds, `§7.2` Gate 2 dual-score & `2022` switch boundaries, and the revised `1 Dec`–`11 Dec` schedule (with formal **Lock Register** & **1-page Change-Control SOP** led by `PW04-MV-01`). | **Overall Tier 1 Verdicts** across all 7 markets (`Pending G2/G4/C&D/M&V` -> final Tier 1) | **`M&V`** (`PW04-MV-01`), **`MKT`**, **`C&D`** | **`Tue 1 Dec`** & **`Mon 7 Dec` (`16:00` Flower call)** | **Rec:** Approve `§2.4` five-gate logic on `1 Dec`; adopt `§7.1` thresholds as working rules pending `7 Dec` `C&D` outputs and Flower lock-date alignment. |
| **`R-08`** | **`PL`** (`G3-02`), **`ES`** (`G5-01`), **`IT`** (`G5-01`), **All Markets** | **Onshore Wind vs. Solar Scope Clarification:** (1) In `PL G3-02`, all **3** documented corporate PPA examples (*H&M/R.Power*, *Auchan/GoldenPeaks*, *Polenergia*) are **Solar PV**, which cannot automatically substitute for onshore-wind supply maturity. (2) In `ES G5-01 = 2` (`+34.7%` 6-yr wind, slowing to `+2.6%` YoY vs. `+330.3%` solar) and `IT G5-01 = 2` (`+4.7%` wind vs. `+17.4%` solar), rapid Solar expansion masks sluggish recent onshore-wind build-out despite strict Onshore-Wind-only modelling in the Reference Portfolio and Gate 2/4. | **`PL` Gate 3 (`G3-02`)** & **`ES`/`IT` Gate 5 (`G5-01`)** formal `PASS` eligibility | **`M&V`** & **Flower** | **`Tue 1 Dec`** (`M&V`) & **`Wed 2 Dec`** (Flower) | **Do not unilaterally downgrade audited `v1.5` scores.** Elevate to `M&V` (`1 Dec`) & Flower (`2 Dec`): rule explicitly whether Solar PPA activity / Solar capacity growth can support formal Gate 3 / Gate 5 `PASS`, or whether `G3-02` / `G5-01` require demonstrated onshore-wind traction. |
| **`R-09`** | **`LT`** (`G3-03` -> **Gate 4**) & **`ES`** (`Gate 2` Wind Capture) | **Cross-Team Quantitative Dependencies:** (1) **`LT` Futures Liquidity (`Gate 4`):** No verified Lithuania-specific traded volume, open interest, or `M/Q/Y` tenor data (potential Gate 4 Deal-breaker watch once `C&D` delivers harmonized futures series; must stay `Pending / Conditional Review` until comparable). (2) **`ES` Onshore Wind Capture Discrepancy:** Deliverable 2's descriptive 2025 annual CSV snapshot reports `ES` onshore-wind capture at **`96.5%` (`0.96`)**, whereas KYOS monthly cross-checks indicated **`<0.90`**; requires `C&D` monthly recalculation & reconciliation. | **`LT` Gate 4** (`Pending` vs. Deal-breaker watch) & **`ES` Gate 2** (`Recent`/`Historical` score) | **`C&D`** (`PW04-CD-01`) & **`M&V`** | **`Mon 30 Nov`** (`C&D` data) & **`Mon 7 Dec`** (`C&D` results) | Keep `LT` Gate 4 as `Interim Evidence — Not Yet Comparable — Pending C&D / M&V` (never auto-`FAIL`); `C&D` to deliver harmonized `M/Q/Y` futures (`30 Nov`/`7 Dec`) and monthly `ES` ENTSO-E vs. KYOS reconciliation (`7 Dec`). |

---

## 9. Priority Cross-Team Coordination Questions (`Revised Schedule`)

### 9.1 To Methodology & Validation (`M&V` — `Tue 1 Dec` Internal Review & `Mon 7 Dec` Lock Prep)
1. Adjudicate Rulings **`R-01` through `R-09`** in `§8` (especially `R-08` Onshore Wind vs. Solar eligibility in `PL`/`ES`/`IT`, `R-04` whether Terna's confirmed phased `25 Nov` MARI access reverts `IT G5-04` to `1`, `R-01`/`R-02` Mandatory/Supporting rules, and `R-03` `SE3` `G5-01` alignment).
2. Approve the **Draft Five-Gate Tier 1 Combining Rule (`§2.4`)** (`SE3` must pass all 5 Gates; `DE-LU` sanity check) and review `MKT`'s **`§7.1` Proposed Gate 3 / Gate 5 Thresholds** (`1 Dec`) while issuing draft **Gate 2 / Gate 4 rules** to `C&D`.
3. Define exact **`Recent` vs. `Historical` Gate 2 windows/weights** and the **`2022 Crisis Switch`** exclusion rule (recording `2023 Contract Year Strike` impact), plus lead the formal **Lock Register** and **1-page Change-Control SOP** (`PW04-MV-01`) ahead of the `7 Dec` `16:00` Flower call.

### 9.2 To Coding & Data (`C&D` — `Mon 30 Nov` Data Delivery & `Mon 7 Dec` Gate 2/4 Conclusions)
1. Deliver harmonized **13-zone strictly Onshore Wind** Gate 2 (`Recent` + `Historical` + `Partial-Year` 2026 view + `2022 Crisis Switch`, monthly UTC) and harmonized **Gate 4 (`M/Q/Y`)** futures datasets to `M&V` (`30 Nov`) and final Gate 2/4 conclusions to `MKT` (`7 Dec`).
2. Reconcile **Spain (`ES`) 2025 onshore-wind capture (`96.5%` annual CSV vs. KYOS `<0.90` monthly)** via monthly recalculation (`R-09`), and verify `LT` futures liquidity availability (`R-09`).
3. Confirm ingestion schema alignment with **`§6`** (`Gate 1`–`Gate 5`, scalar `score_v1_5` / `score_v1` parsing, `R-01`–`R-09`) and retain strict `B19` onshore-wind filtering in `gate2_screen_2026-11-15.csv`.

### 9.3 To Flower (`Wed 2 Dec` Questions, `Mon 7 Dec 16:00` Call & `Fri 11 Dec` Sweden Study Visit)
1. **Technology Scope (`R-08`):** Can Solar PV cPPA deals (`PL`) or Solar-led capacity growth (`ES`, `IT`) support Gate 3 / Gate 5 `PASS` when Reference Portfolio and Gate 2/4 modelling are strictly `100%` Onshore Wind?
2. **Commercial Sizing (`G3-01` / `G3-02`):** What minimum cPPA ticket size (`MW` or `GWh/yr`), tenor, and buyer credit profile define an addressable market—and can a handful of industrial anchors justify entering `LT` (`7.24 TWh` I&C / `7.56 TWh` Non-Res)?
3. **BESS Tariff Reference Asset (`G1-04` / `Gate 5`):** Confirm standard reference BESS parameters (`100 MWh / 25 MW` portfolio alignment, voltage level, annual cycles, and a reference `SE3` node) to compute exact cross-country grid-fee ratios against `<3×` / `3–10×` / `>10× SE3`.
4. **Gate 4 Hedging, Multi-Zone Risk & `11 Dec` Session:** Confirm acceptable hedging routes where exchange liquidity concentrates under 1 year (`ES`, `84.8% < 1 yr`), settles on national index (`IT` PUN Index vs. `SUD`/`SICI` assets), or lacks verified local volume (`LT`), ahead of the `11 Dec` futures price-modelling session.
5. **Operating Model & Data Lock (`Mon 7 Dec 16:00`):** Confirm direct vs. local-partner roles (BRP/BSP/retail sleeve), whether TSO-contracted BESS (`IT` MACSE, `LT` Energy Cells) fits Flower's merchant model, and agree the **new Data Lock date** (`7 Dec 16:00`).
