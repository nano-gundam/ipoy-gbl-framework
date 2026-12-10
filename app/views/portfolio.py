"""Page 1 · Return & risk dashboard: the fixed reference portfolio back-tested in 13 zones.

Gate 4 back-test, reported and not scored (rules-pw04 §3.4): the numbers come from
metrics/gate4_backtest.py; this page adds no score.

The figures here are BACK-TEST figures (mean and minimum of the real contract
years 2020-2025). They are not the EV and ES95 of reference-portfolio-spec-v1
section 4, which need >= 200 simulated contract years and a battery model.
The page says so in a callout, in every label and in the tooltips.
"""

import plotly.graph_objects as go
import streamlit as st

from core import data, ui
from core.scorecards import load_scorecards

MEAN_LABEL = "Back-test mean return"
WORST_LABEL = "Worst back-test year"
NOT_SPEC_HELP = ("Back-test figure from the real contract years, not the spec v1 §4 EV / ES95 "
                 "(those need ≥ 200 simulated contract years and the battery model).")

ui.page_header(
    "Results / Return & risk",
    "Return & risk",
    "The same reference portfolio run in every zone, ranked against the SE3 benchmark.",
)

# ------------------------------------------------------------------ filters
with st.container(key="filters_portfolio"):
    f1, f2, f3 = st.columns([6, 3, 2], vertical_alignment="center")
    f1.markdown(
        f'<p class="note" style="margin:0"><b style="color:{ui.INK}">Reference portfolio</b> · '
        "100 MW onshore wind · 25 MW / 100 MWh battery (standalone) · baseload share 40% · "
        "1-year contract, zero margin · fixed for now, custom inputs later</p>",
        unsafe_allow_html=True,
    )
    exclude_crisis = f2.toggle(
        "Exclude 2022 energy crisis",
        help="Removes contract year 2022 (delivered in 2022) and 2023 (struck on 2022 prices), as in the PW04 "
             "crisis switch.",
    )
    level = f3.segmented_control("Rank by", ["Zones", "Countries"], default="Zones", required=True,
                                 label_visibility="collapsed",
                                 help=f"Countries: Italy is represented by its national reference zone {data.it_reference_zone()}, "
                                      "the zone with the most onshore wind.")

ui.callout(
    "Under development",
    "<b>Not the spec EV / ES95.</b> Every return and risk figure on this page is the <b>Gate 4 back-test</b>: reported, <b>not scored</b> "
    "(PW04 rules §3.4), and not the <b>EV</b> and <b>ES95</b> defined in "
    "reference-portfolio-spec-v1 §4. The spec computes both on at least 200 <i>simulated</i> contract years with "
    "battery PnL included; the simulation method and the battery model are not defined yet. Here, "
    "<b>back-test mean</b> is the average of the real contract years 2020–2025 and <b>worst back-test year</b> is "
    "the lowest of them, for the GBL legs only (no battery, no imbalance).",
)

res = data.portfolio_results(exclude_crisis)
if level == "Countries":
    res = data.add_ranks(res[~res["zone"].str.startswith("IT-") | (res["zone"] == data.it_reference_zone())])
ranked = res[res["ranked"]]
unranked = res[~res["ranked"]]
se3 = res.set_index("zone").loc[data.BENCHMARK]
years = data.contract_year_returns()
all_years = list(years.columns)
kept_years = [y for y in all_years if not (exclude_crisis and y in data.CRISIS_CONTRACT_YEARS)]
c0, c1_ = data.CRISIS_CONTRACT_YEARS
years_note = (f"contract years {all_years[0]}–{all_years[-1]}"
              + (f", without {c0} and {c1_}" if exclude_crisis else ""))


def spark(zone: str) -> list:
    return [round(v * 100, 2) for v in years.loc[zone, kept_years].dropna()]


# --------------------------------------------------------------------- KPIs
best = ranked.sort_values("ev", ascending=False).iloc[0]
safest = ranked.sort_values("worst", ascending=False).iloc[0]
both = ranked[(ranked["zone"] != data.BENCHMARK) & (ranked["ev"] >= se3["ev"]) & (ranked["worst"] >= se3["worst"])]

KPI_H = 178
k1, k2, k3, k4 = st.columns(4)
with k1:
    ui.kpi("best", f"Best return · {best['zone']}", ui.pct(best["ev"]),
           f"{best['ev_gap_pts']:+.1f} pts", delta_description="vs SE3", help=NOT_SPEC_HELP,
           chart=spark(best["zone"]), height=KPI_H)
with k2:
    ui.kpi("safest", f"Mildest worst year · {safest['zone']}", ui.pct(safest["worst"]),
           f"{safest['worst_gap_pts']:+.1f} pts", delta_description=f"vs SE3 · in {int(safest['worst_year'])}",
           help=NOT_SPEC_HELP, chart=spark(safest["zone"]), height=KPI_H)
with k3:
    ui.kpi("se3", "SE3 benchmark", ui.pct(se3["ev"]),
           f"worst {ui.pct(se3['worst'])} in {int(se3['worst_year'])}", delta_color="off", help=NOT_SPEC_HELP,
           chart=spark(data.BENCHMARK), height=KPI_H)
with k4:
    ui.kpi("both", "Beat SE3 on both", f"{len(both)} of {len(ranked) - 1}", "ranked zones", delta_color="off",
           help="Ranked zones whose back-test mean and worst year are both at least SE3's: "
                + (", ".join(both["zone"]) or "none") + ".", height=KPI_H)


# ------------------------------------------------------------- bar charts
def ranked_bar(col: str) -> go.Figure:
    d = ranked.dropna(subset=[col]).sort_values(col)
    colors = [ui.zone_colour(z) for z in d["zone"]]
    fig = go.Figure(go.Bar(
        x=d[col] * 100, y=d["zone"], orientation="h", width=0.6,
        marker=dict(color=colors, cornerradius=4),
        text=[f"{v * 100:+.1f}%" for v in d[col]], textposition="outside", cliponaxis=False,
        textfont=dict(color=ui.INK, size=11), hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
    ))
    fig.add_vline(x=0, line_color=ui.BORDER, line_width=1)
    ui.style_fig(fig, 40 + 30 * len(d))
    fig.update_xaxes(ticksuffix="%", showgrid=True, gridcolor=ui.GRID, linecolor="rgba(0,0,0,0)")
    fig.update_yaxes(showgrid=False, tickfont=dict(color=ui.INK),
                     ticklabelstandoff=46 if (d[col] < 0).any() else 6)
    fig.update_layout(margin=dict(l=4, r=48, t=4, b=8))
    return fig


c1, c2 = st.columns(2)
with c1, ui.card("mean_bar"):
    ui.card_header(f"{MEAN_LABEL} by zone",
                   f"% of the PPA payment per year · {years_note} · <span class='flag'>not spec EV</span>")
    st.plotly_chart(ranked_bar("ev"), key="ev_bar", config=ui.CHART_CONFIG)
with c2, ui.card("worst_bar"):
    ui.card_header(f"{WORST_LABEL} by zone",
                   f"Lowest single contract year · {years_note} · <span class='flag'>not spec ES95</span>")
    st.plotly_chart(ranked_bar("worst"), key="worst_bar", config=ui.CHART_CONFIG)

# -------------------------------------------------- scatter + year detail
c3, c4 = st.columns([7, 5])
with c3, ui.card("scatter"):
    ui.card_header("Return against risk",
                   "Each dot is a ranked zone. Up is a higher back-test mean, right is a milder worst year. "
                   "Dashed lines mark SE3.")
    d = ranked.dropna(subset=["ev", "worst"])
    s = d.sort_values("ev")
    fig = go.Figure(go.Scatter(      # each dot in its zone's flag colour, labelled directly (no legend)
        x=s["worst"] * 100, y=s["ev"] * 100, mode="markers+text", text=s["zone"],
        textposition="middle right", textfont=dict(size=11, color=ui.INK),
        marker=dict(size=[14 if z == data.BENCHMARK else 11 for z in s["zone"]],
                    color=[ui.zone_colour(z) for z in s["zone"]], line=dict(width=2, color="white")),
        hovertemplate="%{text}<br>Worst year %{x:.1f}%<br>Mean %{y:.1f}%<extra></extra>",
    ))
    fig.add_vline(x=se3["worst"] * 100, line_dash="dash", line_color=ui.zone_colour(data.BENCHMARK), line_width=1)
    fig.add_hline(y=se3["ev"] * 100, line_dash="dash", line_color=ui.zone_colour(data.BENCHMARK), line_width=1)
    fig.add_annotation(xref="paper", yref="paper", x=1, y=0.98, text="Better than SE3 on both ↗", showarrow=False,
                       xanchor="right", yanchor="top", font=dict(size=11, color=ui.MUTED))
    ui.style_fig(fig, 380)
    fig.update_xaxes(title_text=f"{WORST_LABEL}, %", title_font=dict(size=12, color=ui.MUTED), showgrid=True,
                     gridcolor=ui.GRID)
    fig.update_yaxes(title_text=f"{MEAN_LABEL}, %", title_font=dict(size=12, color=ui.MUTED))
    st.plotly_chart(fig, key="scatter", config=ui.CHART_CONFIG)

with c4, ui.card("years"):
    ui.card_header("Return by contract year", "One zone against SE3. Each year is struck on the year before.")
    options = [z for z in res["zone"] if z != data.BENCHMARK]
    pick = st.selectbox("Zone", options, index=options.index(best["zone"]) if best["zone"] in options else 0,
                        format_func=data.zone_label, label_visibility="collapsed", key="year_zone")
    fig = go.Figure()
    if exclude_crisis:
        fig.add_vrect(x0=c0 - 0.5, x1=c1_ + 0.5, fillcolor=ui.GRID, opacity=1, line_width=0, layer="below",
                      annotation_text="excluded", annotation_position="top left",
                      annotation_font=dict(size=10, color=ui.MUTED))
    for z, color in [(pick, ui.zone_colour(pick)), (data.BENCHMARK, ui.zone_colour(data.BENCHMARK))]:   # flag colours
        fig.add_trace(go.Scatter(
            x=all_years, y=years.loc[z] * 100, name=z, mode="lines+markers",
            line=dict(color=color, width=2), marker=dict(size=8, color=color, line=dict(width=2, color="white")),
            hovertemplate=f"{z} %{{x}}: %{{y:.1f}}%<extra></extra>",
        ))
    fig.add_hline(y=0, line_color=ui.BORDER, line_width=1)
    ui.style_fig(fig, 318, legend=True)
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(ticksuffix="%")
    ui.sorted_hover(fig, {z: years.loc[z].reindex(all_years) * 100 for z in (pick, data.BENCHMARK)},
                    {z: ui.zone_colour(z) for z in (pick, data.BENCHMARK)}, lambda v: f"{v:.1f}%")
    st.plotly_chart(fig, key="year_line", config=ui.CHART_CONFIG)

# ----------------------------------------------------------------- ranking
cards = load_scorecards()
with ui.card("ranking"):
    ui.card_header("Ranking",
                   "Overall rank = mean of the return rank and the worst-year rank. A display order only: the "
                   "back-test is reported in Gate 4 and gives no score (PW04 rules §3.4).")
    rows = []
    for _, r in ranked.sort_values(["rank_overall", "rank_return"]).iterrows():
        z = r["zone"]
        card = cards["IT" if z.startswith("IT-") else z]
        bench = z == data.BENCHMARK
        rows.append({
            "rank": int(r["rank_overall"]), "zone": ui.zone_cell(z), "zone_id": z,
            "ev": ui.pct(r["ev"]), "ev_gap": "—" if bench else f"{r['ev_gap_pts']:+.1f}",
            "worst": f"{ui.pct(r['worst'])} <span class='muted'>· {int(r['worst_year'])}</span>",
            "worst_gap": "—" if bench else f"{r['worst_gap_pts']:+.1f}",
            "std": ui.pct(r["std"]), "n": int(r["n_years"]),
            "g2": ui.badge(data.gate2_verdict(z, exclude_crisis)),
            "g4": ui.badge(data.gate4_liquidity(z)["verdict"]),
            "g135": ui.badge(card.gate_verdicts.get("overall")),
        })
    ui.table(rows, [
        ("rank", "#", True), ("zone", "Zone", False), ("ev", "Back-test mean", True),
        ("ev_gap", "vs SE3, pts", True), ("worst", "Worst back-test year", True), ("worst_gap", "vs SE3, pts", True),
        ("std", "Std dev", True), ("n", "Years", True),
        ("g2", "Gate 2", False), ("g4", "Gate 4 liquidity", False), ("g135", "Gates 1 · 3 · 5", False),
    ], row_class=lambda r: "bench" if r["zone_id"] == data.BENCHMARK else "")
    if len(unranked):
        ui.note("Not ranked, too few valid contract years: " + ", ".join(
            f"{z} ({n})" for z, n in zip(unranked["zone"], unranked["n_years"])) +
            ". The rule asks for 5 of 6 years, or 3 of 4 without 2022.")

# ------------------------------------------------------ battery + data gaps
c5, c6 = st.columns([5, 7])
with c5, ui.card("battery"):
    ui.card_header("Battery value proxy", f"Mean daily 4-hour spread, last {data.RECENT_MONTHS} months. Ranks zones; does not "
                   "value the battery.")
    b = res.dropna(subset=["spread_4h"]).sort_values("spread_4h", ascending=False)
    ui.table([{"zone": ui.zone_cell(z), "zone_id": z, "s": ui.num(s, 1), "x": ui.num(s / se3["spread_4h"], 2),
               "ub": ui.num(u / 1e6, 2)}
              for z, s, u in zip(b["zone"], b["spread_4h"], b["bess_ub_eur_yr"])],
             [("zone", "Zone", False), ("s", "Spread, €/MWh", True), ("x", "× SE3", True),
              ("ub", "Upper bound, M€/yr", True)],
             row_class=lambda row: "bench" if row["zone_id"] == data.BENCHMARK else "")
    ui.note("Upper bound: one full 100 MWh cycle a day at the 4-hour spread, no losses, no ancillary services.")

with c6, ui.card("gaps"):
    ui.card_header("Missing before this page can show spec EV and ES95",
                   "What the back-test leaves out, and what the team still has to define or collect.")
    ui.table([
        {"i": "Simulation method", "s": ui.badge("FAIL", "Not defined"),
         "w": "How the ≥ 200 contract years per zone are generated (bootstrap, weather × price scenarios)."},
        {"i": "Battery PnL", "s": ui.badge("FAIL", "Not defined"),
         "w": "No formula, efficiency, cycle limit or reserve products; the battery model note cited by the spec "
              "is not in the repo. No ancillary-service prices collected."},
        {"i": "Loss limit L, N, Gate 4 scale", "s": ui.badge("CONDITIONAL", "Awaiting Flower"),
         "w": "L = 0 (Q-F2), N ≥ 200 and the 2 / 5 pt tolerances (Q-F1) are marked [choice]."},
        {"i": "Engine", "s": ui.badge("FAIL", "Not built"),
         "w": "engine/ is empty; this page reads precomputed tables, so custom portfolios are not possible yet."},
        {"i": "EV in EUR", "s": ui.badge("CONDITIONAL", "Partial"),
         "w": "Needs V_P50 per zone from ENTSO-E 14.1.A installed capacity (Q-C3)."},
        {"i": "Volume, imbalance, GoO", "s": ui.badge("ND", "Left out"),
         "w": "Back-test holds wind at V_P50; imbalance cost and GoO value excluded (Q-F6)."},
        {"i": "Forward years", "s": ui.badge("CONDITIONAL", "Partial"),
         "w": "One futures snapshot (23 Oct 2026); Italy has no mapping, Lithuania no volume."},
    ], [("i", "Item", False), ("s", "Status", False), ("w", "What is missing", False)])

ui.note(f"Sources: {data.source_name('backtest_summary')}, {data.source_name('backtest_returns')}, "
        f"{data.source_name('monthly')}, "
        f"{data.source_name('monthly_verdicts')}, {data.source_name('liquidity')}, gate-scorecards-7markets-v1.md.")
