"""Parse the Market Analysis seven-market scorecards (PW03-MR-00, v1).

Source: docs/sources/gate-scorecards-7markets-v1.md. The country sections were
written by different researchers in slightly different layouts, so the parser
only relies on what they share: one table row per check,
`| G1-01 | Question | Score | Evidence | Source |`, and the master matrix.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import streamlit as st

from core.data import SCORECARDS_MD

COUNTRIES = ["SE3", "NL", "DE-LU", "ES", "IT", "PL", "LT"]

# First line of each country section (regex on the heading line).
SECTION_STARTS = [
    ("SE3", r"^# PW03-MR-00 — SE3"),
    ("NL", r"^## 2\. Netherlands"),
    ("DE-LU", r"^## 3\. Germany"),
    ("ES", r"^# PW03-MR-00 — Spain"),
    ("IT", r"^# PW03-MR-00 — Italy"),
    ("PL", r"^# PW03-MR-PL"),
    ("LT", r"^# PW03-MR-LT"),
]
SECTION_END = r"^## Consolidation integrity note"

CHECK_ROW = re.compile(r"^\|\s*(G[135]-0\d)\s*\|")
URL = re.compile(r"https?://[^\s)\];,|]+")

GATES = {
    "1": "Gate 1 — Market access and regulatory feasibility",
    "3": "Gate 3 — Commercial opportunity",
    "5": "Gate 5 — Scalability and market development",
}
MANDATORY = {"G1-01", "G1-07", "G3-01", "G3-02", "G5-01"}


@dataclass
class Check:
    check_id: str
    question: str
    score: str
    evidence: str
    source: str

    @property
    def gate(self) -> str:
        return self.check_id[1]

    @property
    def mandatory(self) -> bool:
        return self.check_id in MANDATORY

    @property
    def urls(self) -> list[str]:
        return URL.findall(self.source) + [u for u in URL.findall(self.evidence) if u not in self.source]


@dataclass
class CountryCard:
    country: str
    checks: dict[str, Check] = field(default_factory=dict)
    gate_verdicts: dict[str, str] = field(default_factory=dict)  # "1"/"3"/"5"/"overall"
    gate_notes: dict[str, str] = field(default_factory=dict)
    matrix_note: str = ""
    section_md: str = ""


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _clean_score(s: str) -> str:
    return s.replace("*", "").strip()


def _verdict_in(text: str) -> str | None:
    m = re.search(r"\b(PASS|CONDITIONAL|FAIL)\b", text)
    return m.group(1) if m else None


@st.cache_data
def load_scorecards() -> dict[str, CountryCard]:
    lines = SCORECARDS_MD.read_text(encoding="utf-8").splitlines()

    # Locate the country sections.
    starts = []
    for country, rx in SECTION_STARTS:
        idx = next(i for i, ln in enumerate(lines) if re.match(rx, ln))
        starts.append((idx, country))
    end = next(i for i, ln in enumerate(lines) if re.match(SECTION_END, ln))
    starts.sort()
    bounds = [(c, s, (starts[k + 1][0] if k + 1 < len(starts) else end)) for k, (s, c) in enumerate(starts)]

    cards: dict[str, CountryCard] = {}
    for country, s, e in bounds:
        card = CountryCard(country=country, section_md="\n".join(lines[s:e]))
        for ln in lines[s:e]:
            # Check rows: five cells and a question (not the Yes/No mandatory summaries).
            if CHECK_ROW.match(ln):
                c = _cells(ln)
                if len(c) >= 5 and c[1] not in ("Yes", "No") and c[0] not in card.checks:
                    card.checks[c[0]] = Check(c[0], c[1], _clean_score(c[2]), c[3], " | ".join(c[4:]))
                continue
            # Gate verdict rows in executive / verdict tables: first cell starts with "Gate N".
            m = re.match(r"^\|\s*\**Gate ([135])\b", ln)
            if m:
                c = _cells(ln)
                verdict = next((_verdict_in(x) for x in c[1:] if _verdict_in(x)), None)
                if verdict and m.group(1) not in card.gate_verdicts:
                    card.gate_verdicts[m.group(1)] = verdict
                    card.gate_notes[m.group(1)] = c[-1]
            # PL / LT: "### Gate 1 verdict: **CONDITIONAL**" followed by a paragraph.
            m = re.match(r"^### Gate ([135]) verdict: \*\*(\w+)\*\*", ln)
            if m and m.group(1) not in card.gate_notes:
                card.gate_verdicts[m.group(1)] = m.group(2)
        # NL / DE-LU: "**NL Gate verdicts:** Gate 1 = **PASS**. ..." paragraph.
        para = re.search(r"\*\*[\w-]+ Gate verdicts:\*\*(.+)", card.section_md)
        if para:
            for g, v in re.findall(r"Gate ([135]) = \*\*(\w+)\*\*", para.group(1)):
                card.gate_verdicts.setdefault(g, v)
            for g in "135":
                card.gate_notes.setdefault(g, para.group(1).strip())
        cards[country] = card

    # Master matrix: the authoritative verdict index.
    in_matrix = False
    for ln in lines:
        if ln.startswith("## Master Country"):
            in_matrix = True
            continue
        if in_matrix and ln.startswith("## "):
            break
        if in_matrix and ln.startswith("| **"):
            c = _cells(ln)
            country = c[0].replace("*", "").strip()
            if country in cards:
                card = cards[country]
                for g, cell in zip(("1", "3", "5", "overall"), c[1:5]):
                    card.gate_verdicts[g] = cell.replace("*", "").strip()
                card.matrix_note = c[5] if len(c) > 5 else ""
    return cards


def card_for_zone(zone: str) -> CountryCard:
    country = "IT" if zone.startswith("IT-") else zone
    return load_scorecards()[country]
