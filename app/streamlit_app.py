"""GRAPE · Green Baseload market screen (iPoY × Flower).

Run from the repo root:
    ../.venv/bin/streamlit run app/streamlit_app.py
"""

from pathlib import Path

import streamlit as st

from core import ui

st.set_page_config(page_title="GBL Market Screen", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

pages = {
    # The two outputs of the screen: the quantitative result first, then the country view.
    "Results": [
        st.Page(ui.PAGE_PORTFOLIO, title="Return & risk (Under development)", icon=":material/monitoring:",
                default=True),
        st.Page(ui.PAGE_VERDICTS, title="Screening summary (Under development)", icon=":material/fact_check:",
                url_path="summary"),
        st.Page(ui.PAGE_COUNTRY, title="Country profile", icon=":material/public:"),
    ],
    # The evidence behind each gate verdict.
    "Evidence by gate": [
        st.Page(ui.PAGE_CHECKLISTS, title="Market Analysis checklists", icon=":material/checklist:"),
        st.Page(ui.PAGE_HISTORY, title="Historical indicators", icon=":material/show_chart:"),
        st.Page(ui.PAGE_LIQUIDITY, title="Futures liquidity", icon=":material/candlestick_chart:"),
    ],
    "Method & data": [
        st.Page(ui.PAGE_THRESHOLDS, title="Thresholds", icon=":material/tune:"),
    ],
    # Hidden from the menu: reached only through the source links on the country page.
    "": [st.Page(ui.PAGE_SOURCES, title="Data sources", visibility="hidden")],
}

st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")

nav = st.navigation(pages, position="sidebar")

with st.sidebar:
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    st.caption("GRAPE · iPoY × Flower  \n7 countries · 13 bidding zones · benchmark SE3")
    st.caption("Definitions: Proposed v1, adjustable until the 11 December Flower visit. "
               "A screening tool, not an investment recommendation.")

nav.run()
