"""Page · Screening summary (under development): the verdicts of all five gates, country by country.

Top: one row per screened country, one column per gate (Flower's five-gate framework), plus how many
gates pass. Gates 1, 3 and 5 come from the Market Analysis scorecards; Gate 2 from the monthly
comparison with SE3 (Italy on its national reference zone); Gate 4 from futures liquidity only.
No combined score is computed: the framework does not define one yet.
Below: the GBL economics (Gate 2) detail per zone, with the reason text and evidence links.
"""
import streamlit as st

from core import data, ui
from core.scorecards import COUNTRIES, card_for_zone

GATE_NAMES = {"1": "Market access", "2": "GBL economics", "3": "Commercial opportunity",
              "4": "Risk & robustness", "5": "Scalability"}
GATE_SOURCE = {"1": "Market Analysis checklist", "2": "Monthly comparison with SE3", "3": "Market Analysis checklist",
               "4": f"Futures liquidity against the {data.GATE4_REFERENCE_LABEL}, provisional",
               "5": "Market Analysis checklist"}

ui.page_header(
    "Results / Screening summary",
    "Screening summary",
    "The verdicts of all five gates for each screened country, side by side.",
)
ui.callout(
    "Under development",
    "This page brings together verdicts that are still <b>Proposed v1</b> and adjustable until the 11 December "
    f"Flower visit. Gate 4 scores futures liquidity only, against the {data.GATE4_REFERENCE_LABEL}, and is "
    "<b>provisional</b>: the futures archive only starts in August 2026. "
    "The return and risk results are reported, not scored. "
    "The framework does not define a combined score across gates yet, so none is computed here.",
)

exclude_crisis = st.toggle(f"Exclude {data.CRISIS_YEAR} (crisis year)",
                           help="PW04 crisis switch: the GBL economics verdict computed without the crisis year's "
                                "months.")
crisis = "excluded" if exclude_crisis else "included"


def country_zone(country: str) -> str:
    """The zone a country's verdicts are read on: Italy uses its national reference zone."""
    return data.it_reference_zone() if country == "IT" else country


# ------------------------------------------------------- overall comparison
with ui.card("overall"):
    ui.card_header("Overall verdicts comparison",
                   "One row per country. Click a country to open its profile. Italy is one country here: its GBL "
                   f"economics verdict is read on {data.it_reference_zone()}, the national reference zone.")
    rows = []
    for c in COUNTRIES:
        z = country_zone(c)
        card = card_for_zone(z)
        v = {"1": card.gate_verdicts.get("1"), "2": data.gate2_verdict(z, exclude_crisis),
             "3": card.gate_verdicts.get("3"), "4": data.gate4_liquidity(z)["verdict"],
             "5": card.gate_verdicts.get("5")}
        n_pass = sum(x == "PASS" for x in v.values())
        rows.append({
            "zone_id": z,
            "country": (f'<a href="country?zone={z}" target="_self" style="color:inherit;text-decoration:none">'
                        f'{ui.zone_cell(c, ui.zone_colour(z))}</a>'),
            "name": ui.esc("Italy" if c == "IT" else data.ZONES[z]["name"]),
            **{f"g{g}": ui.badge(x) for g, x in v.items()},
            "n": f"{n_pass} of 5",
            "ma": ui.badge(card.gate_verdicts.get("overall")),
        })
    ui.table(rows, [("country", "Country", False), ("name", "", False)]
             + [(f"g{g}", f"{GATE_NAMES[g]}<br><span class='muted' style='font-weight:400'>Gate {g}</span>", False)
                for g in GATE_NAMES]
             + [("n", "Gates passed", True),
                ("ma", "Market Analysis overall<br><span class='muted' style='font-weight:400'>Gates 1 · 3 · 5</span>",
                 False)],
             row_class=lambda r: "bench" if r["zone_id"] == data.BENCHMARK else "")
    ui.note(" · ".join(f"<b>{GATE_NAMES[g]}</b>: {GATE_SOURCE[g]}" for g in GATE_NAMES) + ".")
    early = [(c, g, ", ".join(x.check_id for x in checks)) for c in COUNTRIES for g in ("1", "3", "5")
             if (checks := card_for_zone(country_zone(c)).pass_without_verification(g))]
    if early:
        ui.note("<b>Under review</b>: " + "; ".join(f"{c} Gate {g}" for c, g, _ in early) + ". Market Analysis gives a "
                "PASS, but its own rule asks for every mandatory check to be verified ("
                + "; ".join(f"{ids} is not yet" for _, _, ids in early) + ").")

# ------------------------------------------------- GBL economics, by zone
v = data.load("monthly_verdicts")
v = v[v["crisis_2022"] == crisis].copy()
v["order"] = v["zone"].map({z: i for i, z in enumerate(data.ZONE_ORDER)})
v = v.sort_values("order")

with ui.card("g2_verdicts"):
    ui.card_header(f"GBL economics (Gate 2) · detail by zone, {data.CRISIS_YEAR} {crisis}",
                   "Scores: 2 pass, 1 conditional, 0 fail, ND not enough valid months. Capture rate must score 2 "
                   "in both windows for a PASS; the spread only blocks a PASS with a 0. GBL economics has no FAIL: "
                   "a weak result gives CONDITIONAL. Evidence → opens the zone's monthly capture-rate margin against "
                   "SE3 on the Historical indicators page.")
    rows = [{
        "zone": ui.zone_cell(r.zone), "zone_id": r.zone,
        "cr_r": ui.score_badge(r.capture_rate_recent), "cr_h": ui.score_badge(r.capture_rate_historical),
        "sp_r": ui.score_badge(r.spread_4h_recent), "sp_h": ui.score_badge(r.spread_4h_historical),
        "v": ui.badge(r.gate2_verdict), "why": ui.esc(r.reason),
        # Opens the History page on this zone's monthly capture-rate margin vs SE3, same crisis setting.
        "ev": ("" if r.zone == data.BENCHMARK else
               f'<a href="history?zone={r.zone}&crisis={crisis}" target="_self" '
               f'style="white-space:nowrap">Evidence →</a>'),
    } for r in v.itertuples()]
    ui.table(rows, [("zone", "Zone", False), ("cr_r", "Capture rate, recent", False),
                    ("cr_h", "Capture rate, historical", False), ("sp_r", "Spread, recent", False),
                    ("sp_h", "Spread, historical", False), ("v", "Verdict", False), ("why", "Reason", False),
                    ("ev", "", False)],
             row_class=lambda r: "bench" if r["zone_id"] == data.BENCHMARK else
             ("focus" if r["zone_id"] == data.it_reference_zone() else ""))
    ui.note(f"Italy is screened as one country on {data.it_reference_zone()}, the national reference zone (most "
            "onshore wind); the other Italian zones are shown for reference.")

ui.note(f"Sources: {data.source_name('monthly_verdicts')}, {data.source_name('liquidity')}, "
        "pw04_mr_01_tests_v1_9.csv · rules: docs/methods/gate2-gate4-rules-pw04-draft.md · "
        "rule values: config/thresholds_pw04.csv.")
