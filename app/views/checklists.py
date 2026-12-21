"""Page · Market Analysis checklists across countries (Gates 1, 3 and 5).

Top: a score matrix, 15 checks x 7 countries (SE3 first, as the benchmark), grouped by gate with each
gate's verdict above its checks. Filters: one gate, mandatory checks only, checks where countries
differ. Below: one check read across all seven countries, with evidence and source links; and the
spread of scores per country. No total score: the checklists do not define one.
"""
import plotly.graph_objects as go
import streamlit as st

from core import data, ui
from core.scorecards import COUNTRIES, GATES, LONG_TEXT_VERSION, VERSION, load_scorecards

GATE_NAMES = {g: t.split("— ", 1)[-1] for g, t in GATES.items()}
GATE_SHORT = {"1": "Market access", "3": "Commercial", "5": "Scalability"}
SCORE_STATUS = {"2": "PASS", "1": "CONDITIONAL", "0": "FAIL"}
SCORE_LABEL = {"2": "2 · favourable", "1": "1 · partly favourable", "0": "0 · unfavourable",
               "ND": "n.d. · not determined"}

cards = load_scorecards()
zone_of = {c: (data.it_reference_zone() if c == "IT" else c) for c in COUNTRIES}   # for flag colours
all_checks = list(cards["SE3"].checks)                                              # same checks in every card


ui.page_header(
    "Evidence by gate / Market Analysis checklists",
    "Market Analysis checklists",
    f"The {len(all_checks)} checks behind market access, commercial opportunity and scalability, compared across the "
    "seven countries.",
)

# ------------------------------------------------------------------ filters
with st.container(key="filters_checklists"):
    f1, f2, f3, f4 = st.columns([4.4, 1.9, 2.9, 1.9], vertical_alignment="center")
    gate_pick = f1.segmented_control("Gate", ["All", *GATES], default="All", required=True,
                                     format_func=lambda g: g if g == "All" else GATE_SHORT[g],
                                     label_visibility="collapsed")
    mandatory_only = f2.toggle("Mandatory", help="Only mandatory checks: they decide the gate verdict on their own.")
    diff_only = f3.toggle("Countries differ", help="Only checks that do not score the same in every country.")
    mark_open = f4.toggle("Not verified", value=True,
                          help="Mark checks whose evidence is only partly verified, or not found yet.")

def visible(cid: str) -> bool:
    ch = cards["SE3"].checks[cid]
    if gate_pick != "All" and ch.gate != gate_pick:
        return False
    if mandatory_only and not ch.mandatory:
        return False
    if diff_only and len({cards[c].checks[cid].score for c in COUNTRIES}) == 1:
        return False
    return True


shown = [cid for cid in all_checks if visible(cid)]

# -------------------------------------------------------------- the matrix
MATRIX_CSS = f"""
<style>
table.mx {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
.stMarkdown table.mx, .stMarkdown table.mx th, .stMarkdown table.mx td {{ border-left: none !important;
    border-right: none !important; border-top: none !important; }}
table.mx th {{ font-size: 0.75rem; font-weight: 600; color: {ui.MUTED}; background: #F8FAFC !important;
    border-bottom: 1px solid {ui.BORDER} !important; padding: 0.45rem 0.4rem; text-align: center; white-space: nowrap; }}
table.mx th.q {{ text-align: left; }}
table.mx td {{ border-bottom: 1px solid {ui.GRID} !important; padding: 0.38rem 0.4rem; text-align: center;
    background: #FFFFFF !important; vertical-align: middle; }}
table.mx td.q {{ text-align: left; color: {ui.INK}; }}
table.mx td.q a {{ color: {ui.INK}; text-decoration: none; }}
table.mx td.q a:hover {{ color: {ui.PRIMARY}; text-decoration: underline; }}
table.mx td.bench {{ background: #F2F7FC !important; }}
table.mx tr.gate td {{ background: #F8FAFC !important; font-weight: 650; border-top: 1px solid {ui.BORDER} !important; }}
table.mx tr.sel td {{ background: #F5F9FF !important; }}
.cell {{ display: inline-block; min-width: 2.1rem; border-radius: 6px; padding: 0.12rem 0.3rem; font-weight: 650; }}
.m {{ font-size: 0.68rem; font-weight: 700; color: {ui.MUTED}; border: 1px solid {ui.BORDER}; border-radius: 4px;
    padding: 0 0.25rem; margin-left: 0.35rem; }}
.vf {{ color: #8A5A00; font-weight: 700; margin-left: 1px; }}
</style>
"""
st.markdown(MATRIX_CSS, unsafe_allow_html=True)

sel_check = st.query_params.get("check")
sel_check = sel_check if sel_check in all_checks else (shown[0] if shown else all_checks[0])


def score_cell(c) -> str:
    label, fg, bg = ui.STATUS[SCORE_STATUS.get(c.score, "ND")]
    mark = '<span class="vf">†</span>' if mark_open and not c.verified else ""
    return f'<span class="cell" style="color:{fg};background:{bg}">{ui.score_word(c.score)}</span>{mark}'


with ui.card("matrix"):
    ui.card_header("Scores by check and country",
                   "2 favourable · 1 partly favourable · 0 unfavourable · n.d. not determined (not zero). "
                   "<b>M</b> = mandatory check. " + ("<span class='vf'>†</span> = evidence not fully verified. "
                                                      if mark_open else "")
                   + "Click a check to read it across all countries below.")
    head = ('<tr><th class="q">Check</th>' + "".join(
        f'<th>{ui.zone_cell(c, ui.zone_colour(zone_of[c]))}</th>' for c in COUNTRIES) + "</tr>")
    body = []
    for g in GATES:
        ids = [cid for cid in shown if cid[1] == g]
        if not ids:
            continue
        body.append('<tr class="gate"><td class="q">' + ui.esc(GATE_NAMES[g]) + "</td>" + "".join(
            f'<td class="{"bench" if c == data.BENCHMARK else ""}">{ui.badge(cards[c].gate_verdicts.get(g))}</td>'
            for c in COUNTRIES) + "</tr>")
        for cid in ids:
            ch = cards["SE3"].checks[cid]
            m = '<span class="m">M</span>' if ch.mandatory else ""
            body.append(
                f'<tr class="{"sel" if cid == sel_check else ""}"><td class="q">'
                f'<a href="checklists?check={cid}" target="_self"><span class="muted">{cid}</span>&nbsp; '
                f'{ui.esc(ch.question)}</a>{m}</td>'
                + "".join(f'<td class="{"bench" if c == data.BENCHMARK else ""}">{score_cell(cards[c].checks[cid])}'
                          f'</td>' for c in COUNTRIES) + "</tr>")
    if body:
        st.markdown(f'<div style="overflow-x:auto"><table class="mx"><thead>{head}</thead>'
                    f'<tbody>{"".join(body)}</tbody></table></div>', unsafe_allow_html=True)
    else:
        st.info("No check matches these filters.")
    ui.note(f"Showing {len(shown)} of {len(all_checks)} checks. SE3 is the benchmark column; each country is "
            "scored on its own evidence, not against SE3. Italy is one national scorecard.")

# ----------------------------------------------------- one check, 7 countries
left, right = st.columns([8, 4])
with left, ui.card("check_detail"):
    pick = st.selectbox("Check", all_checks, index=all_checks.index(sel_check), key="check_pick",
                        format_func=lambda cid: f"{cid} · {cards['SE3'].checks[cid].question}"
                        + (" · mandatory" if cards["SE3"].checks[cid].mandatory else ""))
    ui.card_header(f"{pick} across the seven countries",
                   f"{GATE_NAMES[pick[1]]}. Open a country for the evidence and its sources.")
    for c in COUNTRIES:
        ch = cards[c].checks[pick]
        flag = "" if ch.verified else f" · {ch.status.lower()}"
        name = "Italy" if c == "IT" else data.ZONES[c]["name"]
        with st.expander(f"{c} · {name} — score {SCORE_LABEL.get(ch.score, ch.score)}{flag}"):
            ui.check_evidence(ch, LONG_TEXT_VERSION)
            st.page_link(ui.PAGE_SOURCES, label=f"Sources for {c} {pick}", icon=":material/link:",
                         query_params={"country": c, "check": pick, "zone": zone_of[c]})

with right, ui.card("spread"):
    ui.card_header("Spread of scores", f"Number of checks per score, all {len(all_checks)} checks. Not a total score.")
    order = ["2", "1", "0", "ND"]
    fig = go.Figure()
    for s in order:
        label, fg, bg = ui.STATUS[SCORE_STATUS.get(s, "ND")]
        counts = [sum(ch.score == s for ch in cards[c].checks.values()) for c in COUNTRIES]
        fig.add_trace(go.Bar(
            y=COUNTRIES, x=counts, orientation="h", name=SCORE_LABEL[s].split(" · ")[0],
            marker=dict(color={"2": "#3BA55C", "1": "#E8B931", "0": "#D64545", "ND": "#C4CAD3"}[s],
                        line=dict(width=1, color="white")),
            text=[str(n) if n else "" for n in counts], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if s in ("2", "0") else ui.INK, size=11),
            hovertemplate=f"%{{y}}: %{{x}} checks scored {SCORE_LABEL[s]}<extra></extra>"))
    ui.style_fig(fig, 330, legend=True)
    fig.update_layout(barmode="stack", margin=dict(l=4, r=8, t=30, b=8), legend_traceorder="normal")
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=ui.INK))
    fig.update_xaxes(showgrid=True, gridcolor=ui.GRID, dtick=4)
    st.plotly_chart(fig, key="spread", config=ui.CHART_CONFIG)
    not_verified = {c: sum(not ch.verified for ch in cards[c].checks.values()) for c in COUNTRIES}
    ui.note("Checks not fully verified: " + ", ".join(f"{c} {n}" for c, n in not_verified.items()) + ".")

ui.note(f"Source: pw04_mr_01_tests_v1_9.csv (PW04-MR-01, {VERSION}); longer evidence text: "
        f"pw04_mr_01_seven_market_consolidated_scorecards_v1_5.md ({LONG_TEXT_VERSION}). The futures check G3-03 is "
        "no longer here: futures liquidity is tested in Gate 4 only.")
