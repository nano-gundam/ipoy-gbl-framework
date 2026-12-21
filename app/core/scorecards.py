"""Read the Market Research checklists for Gates 1, 3 and 5 (PW04-MR-01, v1.9).

Two files in docs/sources:

- ``pw04_mr_01_tests_v1_9.csv`` gives every score, gate verdict, status and source link. One row
  per check and market, made from the v1.9 screening workbook.
- ``pw04_mr_01_seven_market_consolidated_scorecards_v1_5.md`` gives only the longer evidence text
  and the full country scorecard. It is older (29 Nov 2026), so the app always shows its date.

Nothing is scored here: scores and verdicts are shown as Market Research wrote them.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field

import streamlit as st

from core.data import CHECKS_CSV, SCORECARDS_MD

COUNTRIES = ["SE3", "NL", "DE-LU", "ES", "IT", "PL", "LT"]
VERSION = "v1.9, 15 Dec 2026"
LONG_TEXT_VERSION = "v1.5, 29 Nov 2026"

GATES = {
    "1": "Gate 1 — Market access and regulatory feasibility",
    "3": "Gate 3 — Commercial opportunity",
    "5": "Gate 5 — Scalability and market development",
}
# Rule printed in the v1.9 workbook, below each table.
GATE_RULE = ("PASS: no knock-out, and every mandatory check is verified and scores at least 1. "
             "CONDITIONAL: a mandatory check is 0, n.d. or not verified, or a major issue is unresolved. "
             "FAIL: a knock-out is confirmed.")

# "## B.4 Spain (`ES`)" opens a country section of the v1.5 file; the next "## B." or the end closes it.
SECTION = re.compile(r"^## B\.\d .*\(`([A-Z0-9-]+)`\)")
# | G1-01 | question | score | evidence | source | published | checked | type | status |
LONG_ROW_CELLS = 9
CHECK_ROW = re.compile(r"^\|\s*(G[135]-0\d)\s*\|")


@dataclass
class Check:
    check_id: str
    question: str
    topic: str
    score: str
    mandatory: bool
    evidence: str
    urls: list[str]
    status: str                 # Verified | Partially Verified | Open Retrieval
    evidence_type: str          # Reported Fact | Derived Proxy | ...
    published: str
    checked: str
    ruling: str = ""            # open or applied Methodology ruling, as noted in the workbook
    previous_score: str = ""    # e.g. "1 (v1.5)", only where the workbook notes a change
    evidence_long: str = ""     # v1.5 text
    urls_lu: list[str] = field(default_factory=list)     # Luxembourg's own sources (DE-LU only)

    @property
    def gate(self) -> str:
        return self.check_id[1]

    @property
    def verified(self) -> bool:
        return self.status == "Verified"


@dataclass
class CountryCard:
    country: str
    checks: dict[str, Check] = field(default_factory=dict)
    gate_verdicts: dict[str, str] = field(default_factory=dict)  # "1"/"3"/"5"/"overall"
    section_md: str = ""        # full v1.5 country scorecard

    def mandatory_checks(self, gate: str) -> list[Check]:
        return [c for c in self.checks.values() if c.gate == gate and c.mandatory]

    def pass_without_verification(self, gate: str) -> list[Check]:
        """Mandatory checks that the workbook's own rule does not accept for a PASS, when the gate is a PASS."""
        if self.gate_verdicts.get(gate) != "PASS":
            return []
        return [c for c in self.mandatory_checks(gate) if not c.verified or c.score not in ("1", "2")]


def _urls(text: str) -> list[str]:
    return [u for u in text.split("; ") if u]


def _long_texts() -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """The v1.5 file: evidence text per (country, check), and each country's section."""
    texts: dict[tuple[str, str], str] = {}
    sections: dict[str, list[str]] = {}
    country = None
    for ln in SCORECARDS_MD.read_text(encoding="utf-8").splitlines():
        if m := SECTION.match(ln):
            country = m.group(1)
        if country is None:
            continue
        sections.setdefault(country, []).append(ln)
        if m := CHECK_ROW.match(ln):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) == LONG_ROW_CELLS:            # not the shorter "v1 -> v1.5" change table
                texts.setdefault((country, m.group(1)), cells[3])
    return texts, {c: "\n".join(lines) for c, lines in sections.items()}


@st.cache_data
def load_scorecards() -> dict[str, CountryCard]:
    texts, sections = _long_texts()
    cards = {c: CountryCard(country=c, section_md=sections.get(c, "")) for c in COUNTRIES}
    with open(CHECKS_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in (r for r in rows if r["scope"] == "market"):
        card, cid = cards[r["market_code"]], r["check_id"]
        card.checks[cid] = Check(
            check_id=cid, question=r["question"], topic=r["topic"], score=r["score_v1_9"],
            mandatory=r["is_mandatory"] == "true", evidence=r["evidence_summary"], urls=_urls(r["source_urls"]),
            status=r["evidence_status"], evidence_type=r["evidence_type"], published=r["date_published"],
            checked=r["date_checked"], ruling=r["mv_ruling_flag"], previous_score=r["previous_score"],
            evidence_long=texts.get((card.country, cid), ""))
        card.gate_verdicts[cid[1]] = r["gate_verdict_v1_9"]
        card.gate_verdicts["overall"] = r["market_result_v1_9"]
    for r in (r for r in rows if r["scope"] == "LU only"):
        cards[r["market_code"]].checks[r["check_id"]].urls_lu = _urls(r["source_urls"])
    return cards


def card_for_zone(zone: str) -> CountryCard:
    country = "IT" if zone.startswith("IT-") else zone
    return load_scorecards()[country]
