"""Page 4 (hidden) · Data sources for one country and check. Reached from the country page links."""

import streamlit as st

from core import data, ui
from core.scorecards import COUNTRIES, load_scorecards

cards = load_scorecards()
country = st.query_params.get("country", "SE3")
country = country if country in COUNTRIES else "SE3"
check_id = st.query_params.get("check")
back_zone = st.query_params.get("zone", country if country != "IT" else data.it_reference_zone())
card = cards[country]

st.page_link(ui.PAGE_COUNTRY, label="Back to country profile", icon=":material/arrow_back:",
             query_params={"zone": back_zone})
ui.page_header(f"Country profile / {country} / Data sources", check_id or "All checks",
               "Where each piece of evidence in the Market Analysis scorecard comes from.")


def links(c) -> None:
    urls = list(dict.fromkeys(c.urls))
    if urls:
        st.markdown("\n".join(f"- [{u}]({u})" for u in urls))
    else:
        ui.note("No links in this source entry.")


if check_id and check_id in card.checks:
    c = card.checks[check_id]
    left, right = st.columns([5, 7])
    with left, ui.card("source"):
        ui.card_header(ui.esc(c.question),
                       f"{ui.score_badge(c.score)}{' &nbsp;Mandatory check' if c.mandatory else ''}")
        st.markdown("**Source as cited**")
        st.markdown(c.source or "_No source given._")
        st.markdown("**Links**")
        links(c)
        if "VERIFY" in (c.source + c.evidence):
            ui.callout("Verify", "Contains open [VERIFY] items: the link or number has not been checked by "
                       "Market Analysis yet.")
    with right, ui.card("evidence"):
        ui.card_header("Evidence", f"{country} · {check_id}")
        st.markdown(c.evidence)

with ui.card("other"):
    ui.card_header("Other checks for this country" if check_id else "All checks for this country")
    for k, c in card.checks.items():
        if k == check_id:
            continue
        with st.expander(f"{c.check_id} · {c.question}"):
            st.markdown(c.source or "_No source given._")
            links(c)
    with st.expander("Full country scorecard, as written by Market Analysis"):
        st.markdown(card.section_md)
