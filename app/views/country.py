"""Page 2 · Country evaluation: map selector, key indicators against SE3, Gates 1 / 3 / 5.

Layout: header with zone picker; map card beside the gate status and four
market-potential tiles (business demand, industry share, futures liquidity, PPA score;
Sweden / SE3 as the reference); a price and technology indicator table against SE3; the
Market Analysis checklists in tabs, each check expandable, with source links
into the hidden sources page.
"""

import plotly.graph_objects as go
import streamlit as st

from core import data, ui
from core.scorecards import GATE_RULE, LONG_TEXT_VERSION, VERSION, card_for_zone

# ------------------------------------------------------------ zone selection
if "zone" not in st.session_state:
    qp = st.query_params.get("zone")
    st.session_state.zone = qp if qp in data.ZONES else "DE-LU"
# A map click is stored as pending and applied here, before the zone selectbox exists.
if "pending_zone" in st.session_state:
    st.session_state.zone = st.session_state.pop("pending_zone")


MAP_H = 480   # px; sized so the map card matches the gate status and KPI column


def build_map(selected: str) -> go.Figure:
    zones = data.ZONE_ORDER
    # Shade every screened country. Italy is shaded too, because it gets one national verdict, but it is
    # never filled in the selection colour: an Italian zone is part of the country, so selecting one
    # only enlarges its marker (no "IT-SUD = all of Italy"). Sweden stays unshaded: only SE3 is in scope.
    iso = sorted({data.ZONES[z]["iso3"] for z in zones if data.ZONES[z]["whole_country"] or
                  data.ZONES[z]["country"] == "IT"} | {"LUX"})
    sel = data.ZONES[selected]
    sel_iso = sel["iso3"] if sel["whole_country"] else None
    in_sel = [i == sel_iso or (sel_iso == "DEU" and i == "LUX") for i in iso]
    fig = go.Figure()
    fig.add_trace(go.Choropleth(
        locations=iso, z=[1 if s else 0 for s in in_sel], zmin=0, zmax=1, showscale=False,
        colorscale=[[0, "#DDE3EC"], [1, "#B9D5F5"]], marker_line_color="white", marker_line_width=1,
        hoverinfo="skip",
    ))
    it_ref = data.it_reference_zone()
    fig.add_trace(go.Scattergeo(
        lat=[data.ZONES[z]["lat"] for z in zones], lon=[data.ZONES[z]["lon"] for z in zones],
        text=["" if z == it_ref else z for z in zones], customdata=zones,
        hovertext=[f"{z} · Italy's national reference zone" if z == it_ref else z for z in zones],
        mode="markers+text", textposition="top center",
        textfont=dict(size=10, color=[ui.INK if z == selected else ui.MUTED for z in zones], family=ui.SANS),
        marker=dict(
            size=[16 if z == selected else 9 for z in zones],
            color=[ui.zone_colour(z) for z in zones],
            line=dict(width=[3 if z == selected else 1.5 for z in zones], color="white"),
        ),
        hovertemplate="%{hovertext}<extra></extra>",
    ))
    # The reference zone's label sits to the right of its marker, clear of the IT-CSUD marker above it.
    fig.add_trace(go.Scattergeo(
        lat=[data.ZONES[it_ref]["lat"]], lon=[data.ZONES[it_ref]["lon"] + 0.6], customdata=[it_ref],
        text=[f"{it_ref} · national ref."], mode="text", textposition="middle right",
        textfont=dict(size=10, color=ui.INK if it_ref == selected else ui.MUTED, family=ui.SANS),
        hoverinfo="skip",
    ))
    fig.update_geos(scope="europe", projection_type="mercator", lataxis_range=[35, 62], lonaxis_range=[-10, 28],
                    showcountries=True, countrycolor="white", showland=True, landcolor="#F1F3F7",
                    showocean=False, showlakes=False, showframe=False, showcoastlines=False, bgcolor="white")
    fig.update_layout(height=MAP_H, margin=dict(l=0, r=0, t=0, b=0), clickmode="event+select", dragmode=False,
                      paper_bgcolor="white", showlegend=False)
    return fig


# ------------------------------------------------------------------ header
h1, h2 = st.columns([5, 7], vertical_alignment="bottom")
with h2, st.container(key="filters_country"):
    a, b, c = st.columns([5, 3.2, 2], vertical_alignment="center")
    a.selectbox("Zone", data.ZONE_ORDER, key="zone", format_func=data.zone_label, label_visibility="collapsed")
    exclude_crisis = b.toggle("Exclude 2022", key="exclude_crisis",
                              help="Applies to the Gate 2 verdict and the back-test figures.")
    notes_slot = c.empty()          # filled below, once the figures it describes are loaded

zone = st.session_state.zone
st.query_params["zone"] = zone
card = card_for_zone(zone)
cur, ref = data.recent_indicators(zone), data.recent_indicators(data.BENCHMARK)
port = data.portfolio_results(exclude_crisis).set_index("zone")
liq = data.gate4_liquidity(zone)
is_bench = zone == data.BENCHMARK
# Italy is screened as one country: every Italian zone shows the national Gate 2 verdict, read on the
# reference zone (as on the screening summary). Each zone's own verdict is in the Italy zones table.
g2_zone = data.it_reference_zone() if zone.startswith("IT-") else zone
verdicts = {
    "1": card.gate_verdicts.get("1"), "2": data.gate2_verdict(g2_zone, exclude_crisis),
    "3": card.gate_verdicts.get("3"), "4": liq["verdict"], "5": card.gate_verdicts.get("5"),
}
n_pass = sum(v == "PASS" for v in verdicts.values())

with h1:
    if is_bench:
        sub = f"The benchmark: Flower already runs a GBL book here. Passes {n_pass} of 5 gates."
    else:
        sub = (f"Passes {n_pass} of 5 gates · Market Analysis status for Gates 1, 3 and 5: "
               f"{ui.verdict_word(card.gate_verdicts.get('overall')).lower()}.")
    if zone.startswith("IT-"):
        it_ref = data.it_reference_zone()
        if zone == it_ref:
            sub += (f" &nbsp;{ui.role_tag('National reference zone')}<br>Italy is screened as one country, and "
                    "its national verdicts are taken from this zone: the Italian zone with the most onshore wind.")
        else:
            sub += (f"<br>Italy is screened as one country. Its national reference zone is {it_ref}, the zone with "
                    "the most onshore wind; this zone is scored and listed beside it.")
    ui.page_header("Results / Country profile", data.ZONES[zone]["name"], sub)

# Gate names (Flower's five-gate framework; Gates 1, 3, 5 as worded in the Market Analysis scorecards).
GATE_NAMES = {"1": "Market access and regulatory feasibility", "2": "GBL economics", "3": "Commercial opportunity",
              "4": "Risk and robustness", "5": "Scalability and market development"}


# ---------------------------------------------------- map + status + KPIs
m = data.load("monthly")


def ratio_text(x) -> str | None:
    """A volume ratio as text: more decimals for thin markets, none for large ones."""
    return None if ui.is_missing(x) else f"{x:,.{0 if x >= 10 else 2 if x >= 0.1 else 3}f}"


def spark(z: str, col: str) -> list:
    s = m[m["zone"] == z].sort_values("date")[col].dropna().tail(24)
    return [round(v, 3) for v in s]


left, right = st.columns([5, 7])
with left, ui.card("map"):
    ui.card_header("Select a zone")
    # One map key per zone: a zone change (map or selectbox) starts a fresh map with no stored click,
    # so a stored click never fires again and clicking a zone visited before still works.
    event = st.plotly_chart(build_map(zone), key=f"zone_map_{zone}", on_select="rerun", selection_mode="points",
                            config={"displayModeBar": False, "scrollZoom": False})
    pts = event.selection.points if event and event.selection else []
    if pts:
        p = pts[0]
        clicked = p.get("customdata") or data.country_default_zone(p.get("location"))
        if isinstance(clicked, list):
            clicked = clicked[0]
        if clicked in data.ZONES and clicked != zone:
            st.session_state.pending_zone = clicked
            st.rerun()

with right:
    with ui.card("gates"):
        ui.card_header("Gate status")
        st.markdown('<div class="gate-list">' + "".join(
            f'<a href="#gate-{g}" target="_self"><span><b>Gate {g}:</b> {GATE_NAMES[g]}</span>{ui.badge(v)}</a>'
            for g, v in verdicts.items()) + "</div>", unsafe_allow_html=True)

    def delta(v, s, kind):
        if is_bench or ui.is_missing(v) or ui.is_missing(s):
            return None
        return f"{(v / s - 1) * 100:+.1f}%" if kind == "rel" else f"{v - s:+.1f} pts"

    # Market-potential tiles: who could buy GBL, and can Flower hedge it. The price and
    # technology indicators (capture rate, price, negative prices, battery spread) are in the
    # table below.
    ms, ms_ref = data.market_size(zone), data.market_size(data.BENCHMARK)
    KPI_H = 94   # px; one height for all four tiles so their edges line up
    k1, k2 = st.columns(2)
    with k1:
        ui.kpi("demand", f"Business electricity demand, TWh ({ms['year']})", ui.num(ms.get("business_twh"), 1),
               None if is_bench or ui.is_missing(ms.get("business_twh")) else
               f"{(ms['business_twh'] / ms_ref['business_twh'] - 1) * 100:+.0f}%",
               delta_description=f"vs Sweden {ui.num(ms_ref.get('business_twh'), 1)}",
               height=KPI_H,
               help="Industry + commercial and public services, final electricity consumption (Eurostat "
                    "nrg_bal_c, FC_IND_E + FC_OTH_CP_E), the same measure as Gate 3 check G3-01. "
                    "The pool of potential GBL buyers. National figure: SE3 shows all of Sweden, DE-LU "
                    f"shows Germany only, every Italian zone shows all of Italy.")
    with k2:
        ui.kpi("industry", f"Industry share of electricity use ({ms['year']})",
               ui.num(ms.get("industry_share"), 0) + "%",
               delta(ms.get("industry_share"), ms_ref.get("industry_share"), "pts"),
               delta_description=f"vs Sweden {ui.num(ms_ref.get('industry_share'), 0)}%",
               height=KPI_H,
               help="Industry final electricity consumption over all final electricity consumption (Eurostat "
                    "FC_IND_E / FC_E): "
                    f"industry {ui.num(ms.get('industry_twh'), 1)} of {ui.num(ms.get('total_twh'), 1)} TWh. Industrial buyers are Flower's most likely GBL customers. The share "
                    "varies little between markets (about 30–40%), so read it beside the TWh tile.")
    k3, k4 = st.columns(2)
    with k3:
        fv = data.futures_year_volume(zone)
        ratio = None if is_bench else ratio_text(liq["ratio_year"])
        if fv is None:
            ui.kpi("futures", "Year futures traded, GWh per day", "n.d.",
                   delta_description="no EEX futures; traded on Euronext", height=KPI_H,
                   help="This tile shows EEX volume, and Lithuania trades on Euronext only. Its volume, converted to "
                        "MWh, is on the Futures liquidity page and is used in the Gate 4 verdict.")
        else:
            ui.kpi("futures", "Year futures traded, GWh per day", ui.num(fv / 1000, 1),
                   None if ratio is None else f"{ratio}×", delta_color="off",
                   delta_description="" if ratio is None else data.GATE4_REFERENCE_LABEL,
                   height=KPI_H,
                   help="EEX Base Year futures, mean volume per trade date, Aug–Nov 2026 archive window. The ratio is "
                        f"the one behind the Gate 4 verdict: Year volume against the {data.GATE4_REFERENCE_LABEL}, on "
                        "the trade dates both have. Can Flower "
                        "hedge a multi-year fixed price here? Flower called thin futures trading a deal breaker "
                        "(23 Nov 2026). Source: futures_liquidity tables (Gate 4).")
    with k4:
        g302 = card.checks.get("G3-02")
        score = g302.score if g302 else "ND"
        ui.kpi("ppa", "Corporate PPA activity, score of 2", ui.score_word(score),
               delta_description="Market Analysis check G3-02",
               height=KPI_H,
               help="Market Analysis score for corporate PPA activity and buyer appetite: 2 = repeated, material "
                    "public corporate PPAs; 1 = some activity; 0 = little; n.d. = not determined. Evidence is in the "
                    "Gate 3 section below. Deal counts and MW are not shown until they are checked against the "
                    "RE-Source tracker.")
with notes_slot.container():
    ui.data_notes([
        ("Demand, industry share", f"Eurostat <code>nrg_bal_c</code>, year {ms['year']}, national figures"
                                   + (f" ({ms['note']})" if ms.get("note") else "") + "."),
        ("Year futures", "EEX Base Year futures, mean volume per trade date, Aug–Nov 2026."),
        ("PPA score", f"Market Analysis check G3-02 ({VERSION}). Deal counts and MW not shown "
                      "until verified."),
        ("Price & technology", f"Capture rate, price, negative prices and battery spread: table below, "
                               f"{cur['first']} to {cur['last']}."),
    ], key="market_tiles", label="Notes")

# ------------------------------------------------------ Italy: zones and reference zone
if zone.startswith("IT-"):
    it_tab = data.reference_zone_table("IT")
    y0, y1 = it_tab.attrs["years"]
    with ui.card("italy_zones"):
        ui.card_header("Italy's seven zones",
                       f"The national reference zone is chosen by the data on every run (dictionary v1 §5): the "
                       f"zone with the most onshore wind energy, mean of the complete years {y0}–{y1}. All seven "
                       f"zones are scored and listed; another zone with at least 1 TWh/yr that scores better is "
                       f"upside.")
        ref_g2 = data.gate2_verdict(it_tab.index[0], exclude_crisis)
        rank_order = {"PASS": 2, "CONDITIONAL": 1, "FAIL": 0}
        rows = []
        for z, r in it_tab.iterrows():
            g2 = data.gate2_verdict(z, exclude_crisis)
            if r["reference"]:
                role = ui.role_tag("National reference zone")
            elif (r["wind_gwh_yr"] >= 1000 and rank_order.get(g2, -1) > rank_order.get(ref_g2, -1)):
                role = "Upside: scores better than the reference zone"
            else:
                role = "<span class='muted'>Scored, not the reference</span>"
            rows.append({"zone": ui.zone_cell(z), "zone_id": z, "name": data.ZONES[z]["name"],
                         "wind": ui.num(r["wind_gwh_yr"] / 1000, 2), "n": int(r["n_years"]) if r["n_years"] == r["n_years"] else 0,
                         "g2": ui.badge(g2), "role": role})
        ui.table(rows, [("zone", "Zone", False), ("name", "Name", False), ("wind", "Onshore wind, TWh/yr", True),
                        ("n", "Complete years", True), ("g2", "Gate 2", False), ("role", "Role", False)],
                 row_class=lambda r: "focus" if r["zone_id"] == zone else "")
        ui.note("Open point (Q-F3): Italian baseload customers have bought at the national PUN, so the cPPA leg may "
                "carry a zone-vs-PUN basis that this rule does not see.")

# ------------------------------------------------------ indicator table
with ui.card("indicators"):
    ui.card_header(f"{data.ZONES[zone]['name']} ({zone}) against SE3" if not is_bench else "SE3, the benchmark",
                   notes=[
                       ("Window", f"Last 12 complete months: {cur['first']} to {cur['last']}."),
                       ("Back-test", "Real contract years 2020–2025" + (" without 2022 and 2023" if exclude_crisis
                                                                         else "") +
                        ", GBL legs only, wind at V_P50, s = 40%."),
                       ("Not EV / ES95", "Spec v1 §4 defines EV and ES95 on ≥ 200 simulated contract years with "
                                         "battery PnL; neither is available yet."),
                   ], key="indicators")

    def row(label, v, s, fmt, diff_kind):
        if is_bench or ui.is_missing(v) or ui.is_missing(s):
            d = "—"
        elif diff_kind == "rel":
            d = f"{(v / s - 1) * 100:+.1f}%"
        elif diff_kind == "ret":
            d = f"{(v - s) * 100:+.1f} pts"
        else:
            d = f"{v - s:+.1f} pts"
        return {"label": label, "v": fmt(v), "s": fmt(s), "d": d}

    ui.table([
        row("Wind capture rate", cur["capture_rate"], ref["capture_rate"], lambda x: ui.num(x, 3), "rel"),
        row("Day-ahead price, €/MWh", cur["price"], ref["price"], lambda x: ui.num(x, 1), "rel"),
        row("Negative-price time", cur["neg_share"], ref["neg_share"], lambda x: ui.num(x, 1) + "%", "pts"),
        row("Battery 4-hour spread, €/MWh", cur["spread_4h"], ref["spread_4h"], lambda x: ui.num(x, 1), "rel"),
        row("Back-test mean return <span class='flag'>· not spec EV</span>", port.loc[zone, "ev"],
            port.loc[data.BENCHMARK, "ev"], ui.pct, "ret"),
        row("Worst back-test year <span class='flag'>· not spec ES95</span>", port.loc[zone, "worst"],
            port.loc[data.BENCHMARK, "worst"], ui.pct, "ret"),
    ], [("label", "Indicator", False), ("v", ui.zone_cell(zone), True),
        ("s", ui.zone_cell(data.BENCHMARK), True), ("d", "Difference", True)])

# ------------------------------------------------------------ gate details
# One section per gate, each with an HTML anchor (#gate-1 ... #gate-5) that the gate status rows link to.
with ui.card("checklists"):
    ui.card_header("Gate details", notes=[
        ("Check scores", "2 favourable · 1 partly · 0 unfavourable · n.d. not determined (not zero)."),
        ("Gates 1, 3, 5", f"Market Analysis checklists, {VERSION}: pw04_mr_01_tests_v1_9.csv. Longer evidence "
                          f"text: {LONG_TEXT_VERSION}."),
        ("Gates 2, 4", "Methodology & Validation rules and tables (PW04)."),
    ], key="gate_details")
    for g in GATE_NAMES:
        st.markdown(f'<div id="gate-{g}" class="gate-head"><span><b>Gate {g}:</b> {GATE_NAMES[g]}</span>'
                    f'{ui.badge(verdicts[g])}</div>', unsafe_allow_html=True)
        if g in ("1", "3", "5"):
            st.page_link(ui.PAGE_CHECKLISTS, label="Compare these checks across all countries",
                         icon=":material/checklist:")
            if early := card.pass_without_verification(g):
                ui.callout("Under review", "Market Analysis gives this gate a PASS, but the rule in its own workbook asks "
                           "for every mandatory check to be verified. Not yet: "
                           + ", ".join(f"{c.check_id} ({c.status.lower()})" for c in early)
                           + ". Market Analysis and Methodology still have to settle it.")
            with st.expander("Why this verdict"):
                st.markdown("Mandatory checks of this gate:\n" + "\n".join(
                    f"- **{c.check_id}** {c.question} Score {ui.score_word(c.score)}, {c.status.lower()}."
                    for c in card.mandatory_checks(g)))
                ui.note(f"Rule in the workbook. {GATE_RULE}")
            for c in (c for c in card.checks.values() if c.gate == g):
                tail = " · mandatory" if c.mandatory else ""
                with st.expander(f"{c.check_id} · {c.question} — score {ui.score_word(c.score)}{tail}"):
                    ui.check_evidence(c, LONG_TEXT_VERSION)
                    st.page_link(ui.PAGE_SOURCES, label=f"Sources for {c.check_id}", icon=":material/link:",
                                 query_params={"country": card.country, "check": c.check_id, "zone": zone})
        elif g == "2":
            reason = data.gate2_reason(g2_zone, exclude_crisis)
            st.markdown("Monthly comparison with SE3 (Methodology & Validation, rules PW04): onshore wind capture "
                        "rate and battery 4-hour spread, each on a recent and a historical window"
                        + (", 2022 excluded" if exclude_crisis else "") + ". Gate 2 has no FAIL: a weak result is "
                        "CONDITIONAL." + (f" Italy's verdict comes from {g2_zone}." if g2_zone != zone else "")
                        + (f"  \n**Reason:** {ui.esc(reason)}" if reason else ""))
            l1, l2, _ = st.columns([2, 2, 5])
            l1.page_link(ui.PAGE_VERDICTS, label="Screening summary", icon=":material/fact_check:")
            l2.page_link(ui.PAGE_HISTORY, label="Historical indicators", icon=":material/show_chart:")
        else:
            st.markdown("Scored today on **futures liquidity only**: Base futures volume for Month, Quarter and "
                        f"Year contracts against the {data.GATE4_REFERENCE_LABEL} (2 = at least its volume, 1 = at "
                        "least half, 0 = below). **Provisional**: the futures archive only starts in August 2026. The "
                        "spec v1 EV and ES95 of the reference portfolio are not scored yet."
                        + (f"  \n**Scores (Month · Quarter · Year):** {liq['scores']}" if liq.get("scores") else "")
                        + (f"  \n**Reason:** {ui.esc(liq['reason'])}" if liq.get("reason") else ""))
            l1, l2, _ = st.columns([2, 2, 5])
            l1.page_link(ui.PAGE_LIQUIDITY, label="Futures liquidity", icon=":material/candlestick_chart:")
            l2.page_link(ui.PAGE_PORTFOLIO, label="Return & risk", icon=":material/monitoring:")
