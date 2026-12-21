"""Page · Gate 4 futures liquidity (ported from dashboard/app.py: liquidity verdicts and the
Futures liquidity tab), plus the under-development views on the merged EEX + Euronext data. Reads the finished
tables of metrics/futures_liquidity.py, futures_churn.py and futures_depth.py only."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core import data, ui

AREA_LABEL = {"DE": "DE", "IT": "IT", "ES": "ES", "NL": "NL", "PL": "PL", "SE3": "SE3",
              "LT": "LT", "NORDIC": "Nordic system (reference)"}
AREA_ORDER = ["DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL", "LT"]
PRODUCTS = ["Month", "Quarter", "Year"]
# The reference that gives the Gate 4 verdict first, then the ones shown for comparison.
REFERENCES = dict(sorted(data.FUTURES_REFERENCES.items(), key=lambda kv: kv[0] != data.GATE4_REFERENCE))
# 1 lot = 1 MW: line "Trade Lot", sections 2.1-2.3 (system price) and 2.6-2.8 (EPAD)
LOT_SOURCE = ("https://connect2.euronext.com/sites/default/files/it-documentation/29-august-2025-contract-"
              "specifications-nordics-and-baltic-epad-power-derivatives.pdf")
PRODUCT_COLOURS = ["#1F2937", "#5B6573", "#AEB6C2"]   # Month · Quarter · Year: one neutral ramp, not zone colours
PRODUCT_TEXT = ["white", "white", ui.INK]

thr = data.thresholds().set_index(["gate", "setting"])["value"]

ui.page_header(
    "Evidence by gate / Futures liquidity",
    "Futures liquidity",
    "Gate 4 deal breaker: can a one-year GBL contract be hedged on an exchange? Each market's base-load futures "
    "volume against SE3's, which is already thin.",
)

# ------------------------------------------------------------- verdicts
lv = data.load("liquidity")
with ui.card("liq_verdicts"):
    ui.card_header("Liquidity verdict, against each SE3 reference",
                   f"The Gate 4 verdict is the one against the {data.GATE4_REFERENCE_LABEL}. It is provisional: the "
                   "futures archive only starts in August 2026. The other references are for comparison only. "
                   f"Volume ratio to the reference, per product: score 2 if at least {thr['gate4', 'pass_ratio']}, "
                   f"score 1 if at least {thr['gate4', 'conditional_ratio']}, else 0. FAIL if Year and Quarter "
                   "both score 0; PASS if all three score 2. The references are "
                   "never combined: a market's volume comes from "
                   "the reference's exchange when the market trades there, otherwise from the exchange that lists "
                   "it, over the trade dates both have. Euronext lots are converted to MWh: 1 lot = "
                   f"{thr['gate4', 'euronext_lot_mw']} MW in every delivery hour "
                   f"(<a href='{LOT_SOURCE}'>Euronext contract specifications, 29 Aug 2025, Trade Lot</a>).")
    boxes = [c for _ in range(2) for c in st.columns(2)]
    for box, (ref, label) in zip(boxes, REFERENCES.items()):
        title = f"Against {label}" + (" · Gate 4 verdict" if ref == data.GATE4_REFERENCE else " · comparison only")
        r = lv[lv["reference"] == ref].copy()
        r["order"] = r["futures_area"].map({a: i for i, a in enumerate(AREA_ORDER)})
        with box:
            st.markdown(f"**{title}**")
            ui.table([{"m": ui.esc(AREA_LABEL.get(x.futures_area, x.futures_area))
                       + (f' <span class="muted">({x.volume_source.title()})</span>'
                          if x.volume_source != REFERENCES[ref].split(" ")[0].upper() else ""),
                       "s": f"{x.score_month} · {x.score_quarter} · {x.score_year}",
                       "v": ui.badge(x.gate4_liquidity_verdict), "why": ui.esc(x.reason)}
                      for x in r.sort_values("order").itertuples()],
                     [("m", "Market", False), ("s", "M · Q · Y", True), ("v", "Verdict", False),
                      ("why", "Reason", False)])

# -------------------------------------------------------------- volumes
liq = data.load("liquidity_volumes")
cd = data.load("liquidity_common_dates")
w = liq[(liq["period"] == "window") & (liq["view"] == "all_listed") & (liq["product"] == "Base")]
first_day, last_day = w["period_first_date"].min(), w["period_last_date"].max()

with ui.card("liq_volume"):
    with_eu = st.toggle("Add Euronext, on the trade dates both exchanges have", value=False, key="vol_eu")
    if with_eu:
        bars = cd[(cd["product"] == "Base") & cd["maturity_type"].isin(PRODUCTS)]
        on_euronext = set(bars.loc[bars["source"] == "EURONEXT", "futures_area"])
        exchange = {"EEX": "EEX", "EURONEXT": "Euronext"}
        bars = bars.assign(label=[f"{'Nordic system' if a == 'NORDIC' else a} ({exchange[x]})"
                                  if a in on_euronext else AREA_LABEL[a]
                                  for a, x in zip(bars["futures_area"], bars["source"])])
        span = (f"trade dates {bars['period_first_date'].min()} to {bars['period_last_date'].max()} "
                f"({int(bars['trade_dates'].max())} dates with readings from both exchanges)")
        note = ("Each exchange is its own bar; volumes are never added. Euronext lots are converted to MWh "
                f"(1 lot = {thr['gate4', 'euronext_lot_mw']} MW in every delivery hour).")
        vol_file = data.source_name("liquidity_common_dates")
    else:
        bars = w.assign(label=w["futures_area"].map(AREA_LABEL), source="EEX")
        span = f"whole window {first_day} to {last_day}, EEX only"
        note = "Switch on Euronext above to add LT and the Euronext SE3 and Nordic contracts."
        vol_file = data.source_name("liquidity_volumes")
    ui.card_header("Base-load futures volume traded, by product",
                   f"Total over the {span}, all listed contracts. Products are kept apart. {note} "
                   "Log scale: DE trades tens of thousands of times SE3's volume.")
    order = {a: i for i, a in enumerate(AREA_ORDER)}
    labels = list(dict.fromkeys(bars.sort_values(["futures_area", "source"], key=lambda c: c.map(order)
                                                 if c.name == "futures_area" else c)["label"]))
    fig = go.Figure()
    for p, colour in zip(PRODUCTS, PRODUCT_COLOURS):
        dd = bars[bars["maturity_type"] == p].set_index("label").reindex(labels)
        fig.add_trace(go.Bar(x=labels, y=dd["total_mwh"].where(dd["total_mwh"] > 0), name=p,
                             marker={"color": colour, "line": {"width": 0}, "cornerradius": 4},
                             hovertemplate="%{y:,.0f} MWh<extra>%{x}, " + p + "</extra>"))
    ui.style_fig(fig, 420, legend=True)
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.06)
    fig.update_yaxes(type="log", tickformat="~s", title_text="MWh traded (log scale)",
                     title_font=dict(size=12, color=ui.MUTED))
    st.plotly_chart(fig, key="liq_bar", config=ui.CHART_CONFIG)
    no_trade = [f"{l}, {p}" for l, p, v in zip(bars["label"], bars["maturity_type"], bars["total_mwh"]) if v == 0]
    if no_trade:
        ui.note("No bar where nothing traded: " + "; ".join(no_trade) + ".")
    ui.callout("Read with care", "Exchange-cleared volume is not total liquidity. Much hedging is bilateral (OTC) "
               "and shows in neither exchange. A low number can mean bilateral trading, not an illiquid market.")
    with st.expander("Data table"):
        cols = ["source", "futures_area", "maturity_type", "total_mwh", "days_traded", "trade_dates"]
        st.dataframe(bars[cols + ["max_trades"] if with_eu else cols], hide_index=True, width="stretch")
        if with_eu:
            ui.note("max_trades: lots traded. Each trade is at least one lot, so there were at most this many "
                    "trades. Neither exchange publishes trade counts for free.")
        ui.note(f"Source: {vol_file}")

# ---------------------------------------------------------------- ratios
with ui.card("liq_ratio"):
    ui.card_header("Ratio to SE3, by product", "Market volume divided by the reference volume on the trade "
                   "dates both have; the ratios behind the verdicts above. ND: not measured.")
    ref_label = st.segmented_control("SE3 reference", list(REFERENCES.values()), default=data.GATE4_REFERENCE_LABEL,
                                     key="ratio_ref", label_visibility="collapsed") or data.GATE4_REFERENCE_LABEL
    ref = next(k for k, v in REFERENCES.items() if v == ref_label)
    rr_ = lv[lv["reference"] == ref].set_index("futures_area")
    rr_ = rr_.reindex([a for a in AREA_ORDER if a in rr_.index])
    t = rr_[[f"ratio_{p.lower()}" for p in PRODUCTS]].map(lambda x: "ND" if pd.isna(x) else f"{x:,.3f}")
    t.columns = PRODUCTS
    t["Volume from"] = rr_["volume_source"].str.title()
    t.index = pd.Index([AREA_LABEL[a] for a in t.index], name="Market")
    st.table(t)

# ------------------------------------------------ indicators under testing
with ui.card("liq_beta_switch"):
    ui.card_header("Indicators under testing",
                   "Churn ratio, contract mix, lead time and robustness, on EEX and Euronext volume added together. "
                   "Exploratory: methods still under discussion, not part of any gate verdict. Unlike the Gate 4 "
                   "verdicts above, these views add the two exchanges (findings log 4.2).")
    show_beta = st.toggle("Show indicators under testing (Beta)", value=False, key="show_beta")

if show_beta:
    # ------------------------------------------------------- venues and data
    ch_all, ts_all, rb_all = data.load("churn"), data.load("term_structure"), data.load("robustness")
    VENUE_VIEWS = {"EEX + Euronext": "EEX+Euronext", "EEX only": "EEX"}
    EURONEXT_AREAS = {"SE3": "SE3 EPAD", "NORDIC": "Nordic System Price", "LT": "Lithuania EPAD"}
    SOURCES = [
        ("ECC clearing circular: EEX Nordic zonal futures (incl. SE3) are cleared by European Commodity Clearing",
         "https://www.ecc.de/fileadmin/Global/News/ECC/ECC_Circulars/2024/20240109_ECC_Clearing_Circular_No._02_EEX_Nordic_Zonal_Power_Futures.pdf"),
        ("Euronext: Euronext Nord Pool Power Futures trade on Optiq and are cleared by Euronext Clearing (Mar 2026)",
         "https://live.euronext.com/en/products/equities/company-news/2026-03-19-euronext-successfully-launches-euronext-nord-pool-power"),
        ("EEX Group 2025 volume report: EEX reports its own volumes and its share of open interest across venues "
         "(ESMA data)", "https://www.eex.com/fileadmin/Global/News/EEX/EEX_Press_Release/2026/20260113_EEX_Group_Y2025_Volumes_Final.pdf"),
        ("EEX Nordic Power presentation (Nov 2026): system price future + zonal future = EPAD position",
         "https://www.eex.com/fileadmin/EEX/Markets/Power_Derivates_Market/Power_Nordics/2026-11-03_Nordic_Power_Presentation.pdf"),
        ("Euronext contract specifications, 29 Aug 2025, line \"Trade Lot\" (1 MW): sections 2.1 to 2.3 for the system "
         "price, 2.6 to 2.8 for EPADs", LOT_SOURCE),
    ]

    with ui.card("liq_venues"):
        c0 = ch_all.iloc[0]
        ui.card_header("Exploratory views below: EEX and Euronext together",
                       f"Base-load futures, trade dates {c0.window_first_date} to {c0.window_last_date} that both "
                       f"venues cover ({int(c0.common_trade_dates)} of {int(c0.eex_trade_dates_in_span)} EEX trade "
                       "dates). Switch to EEX only to see what the merge changes, on the same dates.")
        venue_pick = st.segmented_control("Venues", list(VENUE_VIEWS), default="EEX + Euronext", key="venues",
                                          label_visibility="collapsed") or "EEX + Euronext"
        VIEW = VENUE_VIEWS[venue_pick]
        eu_share = ch_all[(ch_all["venues"] == "EEX+Euronext") & (ch_all["maturity_type"] == "All")
                          ].set_index("futures_area")["euronext_share_of_volume"]
        ui.callout("Euronext data quality",
                   "Markets marked * include Euronext volume ("
                   + "; ".join(f"{AREA_LABEL[a].split(' ')[0]}: {EURONEXT_AREAS[a]}, {eu_share.get(a, float('nan')):.0%} "
                               "of volume" for a in EURONEXT_AREAS if a in eu_share.index)
                   + "). Lower quality than EEX: (1) Euronext serves only today's snapshot, so a day our collector "
                   "missed is lost; collection starts 18 Sep 2026 and misses "
                   f"{int(c0.eex_trade_dates_in_span - c0.common_trade_dates)} trade dates since, which both views "
                   "leave out. (2) Volume is published in lots and converted here as lots × delivery hours "
                   "(1 lot = 1 MW, per Euronext's specification; the same formula reproduces all of EEX's own "
                   "lots-to-MWh figures). (3) The trade date comes from the page's update stamp; only each day's "
                   "final reading is kept. (4) For SE3, Euronext trades the EPAD, the price difference to the "
                   "Nordic system price, while EEX trades the full SE3 price.")
        with st.expander("Why adding EEX and Euronext does not double count"):
            st.markdown(
                "- **Separate venues and clearing houses.** A trade is executed on, or registered at, one venue and "
                "cleared by that venue's clearing house: EEX by European Commodity Clearing (ECC), Euronext by "
                "Euronext Clearing. Each venue publishes only its own trades, so no trade appears in both feeds. "
                "EEX's volume also includes OTC deals registered for clearing at EEX; those are not on Euronext.\n"
                "- **No double count inside Euronext either.** An SE3 price hedge on Euronext is two contracts: a "
                "Nordic system future plus an SE3 EPAD. Here SE3 counts only the EPAD, and the system future counts "
                "only under the Nordic reference, so one hedge is never added twice.\n"
                "- **What the sources show and what is our inference.** The sources below document the separate "
                "venues, clearing houses and contract units. No source says in one sentence that EEX and Euronext "
                "volumes do not overlap; that follows from each trade being cleared by exactly one clearing house.")
            st.markdown("\n".join(f"{i}. [{txt}]({url})" for i, (txt, url) in enumerate(SOURCES, start=1)))


    def mlabel(a: str) -> str:
        """Market label; * when the shown numbers include Euronext volume."""
        star = VIEW == "EEX+Euronext" and a in EURONEXT_AREAS
        return AREA_LABEL[a] + ("*" if star else "")


    ch = ch_all[ch_all["venues"] == VIEW]
    ts = ts_all[ts_all["venues"] == VIEW]
    ch_areas = [a for a in AREA_ORDER if a in set(ch["futures_area"])]

    # ---------------------------------------------------------------- churn


    def _times(x: float) -> str:
        return "ND" if pd.isna(x) else (f"{x:,.1f}×" if x >= 1 else f"{x:,.3f}×" if x >= 0.001 else f"{x:,.4f}×")


    with ui.card("liq_churn"):
        ui.card_header(f"Churn ratio: futures traded per MWh consumed ({venue_pick})",
                       "Base-load futures volume traded on the dates above, divided by the electricity the same zone(s) "
                       "consumed over those dates (ENTSO-E actual total load). "
                       "1.0× means the market traded its own consumption once. Linear scale: market size is "
                       "already taken out, so the remaining gap is real difference in trading activity.")
        pick = st.segmented_control("Contracts", ["All", *PRODUCTS], default="All", key="churn_product",
                                    label_visibility="collapsed") or "All"
        d = ch[ch["maturity_type"] == pick].set_index("futures_area").reindex(ch_areas)
        d = d.sort_values("churn", ascending=False)               # largest on the left
        colours = [ui.area_colour(a) for a in d.index]
        fig = go.Figure(go.Bar(
            x=[mlabel(a) for a in d.index], y=d["churn"],
            marker={"color": colours, "line": {"width": 0}, "cornerradius": 4},
            text=[_times(v) for v in d["churn"]], textposition="outside", cliponaxis=False,
            customdata=d[["volume_mwh", "load_mwh"]].to_numpy() / 1e6,
            hovertemplate="%{y:.4f}× · traded %{customdata[0]:,.2f} TWh / consumed %{customdata[1]:,.1f} TWh"
                          "<extra>%{x}</extra>"))
        ui.style_fig(fig, 380)
        fig.update_yaxes(showgrid=True, gridcolor=ui.GRID, title_text=f"Churn, {pick.lower()} contracts "
                         "(volume ÷ consumption)", title_font=dict(size=12, color=ui.MUTED))
        fig.update_xaxes(showgrid=False)
        fig.update_layout(margin=dict(t=28), bargap=0.35)
        st.plotly_chart(fig, key="churn_bar", config=ui.CHART_CONFIG)
        ui.note("Nordic system (grey) is set against the consumption of all Nordic zones (SE1–4, NO1–5, FI, DK1–2); "
                "Italy against all seven Italian zones, as the Italian future settles on the national price."
                + (" LT is not shown: it has no EEX futures." if "LT" not in ch_areas else ""))
        a0 = ch[ch["maturity_type"] == "All"]
        gap = (a0["load_hours_missing"] / (a0["load_hours"] * a0["load_zones"].str.split().str.len())).max()
        if gap > 0.01:
            ui.note(f"Load data ends before the trading window: up to {gap:.0%} of hours are filled with the "
                    "window's mean load. Late-autumn load is above that mean, so churn is slightly overstated; "
                    "refresh the ENTSO-E load and rerun <code>python -m metrics.futures_churn</code> to close it.")

        t = ch.pivot_table(index="futures_area", columns="maturity_type", values="churn").reindex(ch_areas)
        allp = ch[ch["maturity_type"] == "All"].set_index("futures_area").reindex(ch_areas)
        rows = [{"m": ui.esc(mlabel(a)), "load": f"{allp.loc[a, 'load_mwh'] / 1e6:,.1f}",
                 **{p: _times(t.loc[a, p]) for p in (*PRODUCTS, "All")},
                 "se3": _times(allp.loc[a, "churn_ratio_to_se3_zonal"]),
                 "nord": _times(allp.loc[a, "churn_ratio_to_nordic_system"])} for a in ch_areas]
        with st.expander("Churn table, all contract types"):
            ui.table(rows, [("m", "Market", False), ("load", "Consumed (TWh)", True),
                            *[(p, p, True) for p in PRODUCTS], ("All", "All", True),
                            ("se3", "All vs SE3", True), ("nord", "All vs Nordic", True)])

    with ui.card("liq_mix"):
        ui.card_header(f"Which contracts carry the volume ({venue_pick})",
                       "Share of each market's traded MWh by contract type, same window. A market whose volume sits "
                       "almost entirely in one type depends on that one contract; read with the churn above.")
        m = ch[ch["maturity_type"].isin(PRODUCTS)].pivot_table(index="futures_area", columns="maturity_type",
                                                              values="share_of_area_volume").reindex(ch_areas[::-1])
        fig = go.Figure()
        for p, colour, tcol in zip(PRODUCTS, PRODUCT_COLOURS, PRODUCT_TEXT):
            fig.add_trace(go.Bar(y=[mlabel(a) for a in m.index], x=m[p], name=p, orientation="h",
                                 marker={"color": colour, "line": {"width": 0}},
                                 text=[f"{v:.0%}" if v >= 0.06 else "" for v in m[p]], textposition="inside",
                                 insidetextanchor="middle", textfont=dict(color=tcol),
                                 hovertemplate="%{x:.1%}<extra>%{y}, " + p + "</extra>"))
        ui.style_fig(fig, 320, legend=True)
        fig.update_layout(barmode="stack", bargap=0.3)
        fig.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=True, gridcolor=ui.GRID)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, key="churn_mix", config=ui.CHART_CONFIG)
        yr = ch[ch["maturity_type"] == "Year"].set_index("futures_area")
        thin = "; ".join(f"{a}: {yr.loc[a, 'volume_mwh']:,.0f} MWh of Year contracts, about "
                         f"{yr.loc[a, 'volume_mwh'] / 8760:,.0f} MW-years ({yr.loc[a, 'share_of_area_volume']:.0%} "
                         "of its volume)" for a in ("SE3", "PL") if a in yr.index)
        ui.callout("Read with care", f"Thin markets are made of a handful of trades ({thin}), so one deal can "
                   "reshape the mix. Exchange-cleared volume only: hedging done bilaterally (OTC, not cleared) shows "
                   "on neither venue.")

    # -------------------------------------------------------- term structure
    rb = rb_all[rb_all["venues"] == VIEW].set_index(["futures_area", "maturity_type"])
    BUCKETS = ["<3M", "3-12M", ">12M"]
    BUCKET_LABEL = {"<3M": "Under 3 months", "3-12M": "3 to 12 months", ">12M": "Over 12 months"}
    BUCKET_COLOURS = ["#A9CBF2", "#5C9EE8", "#1B5FAE"]          # near -> far, light -> dark

    with ui.card("liq_term"):
        ui.card_header(f"How far ahead each market trades ({venue_pick})",
                       f"Share of traded MWh by lead time: trade date to the start of delivery, "
                       f"{ts['window_first_date'].iloc[0]} to {ts['window_last_date'].iloc[0]}. A market with "
                       "volume over 12 months out lets a GBL be hedged well before it starts.")
        pick_t = st.segmented_control("Contracts", ["All", *PRODUCTS], default="All", key="term_product",
                                      label_visibility="collapsed") or "All"
        s = ts[ts["maturity_type"] == pick_t].pivot_table(index="futures_area", columns="lead_bucket",
                                                          values="share_of_volume").reindex(ch_areas[::-1])
        fig = go.Figure()
        for b, colour in zip(BUCKETS, BUCKET_COLOURS):
            fig.add_trace(go.Bar(y=[mlabel(a) for a in s.index], x=s[b], name=BUCKET_LABEL[b], orientation="h",
                                 marker={"color": colour, "line": {"width": 0}},
                                 text=[f"{v:.0%}" if v >= 0.06 else "" for v in s[b]], textposition="inside",
                                 insidetextanchor="middle", textfont=dict(color="white" if b != "<3M" else ui.INK),
                                 hovertemplate="%{x:.1%} of volume<extra>%{y}, " + BUCKET_LABEL[b] + "</extra>"))
        ui.style_fig(fig, 320, legend=True)
        fig.update_layout(barmode="stack", bargap=0.3)
        fig.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=True, gridcolor=ui.GRID)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, key="term_bar", config=ui.CHART_CONFIG)

        hz = ts.groupby(["futures_area", "maturity_type"])["max_lead_months_traded"].first().unstack()
        rows = [{"m": ui.esc(mlabel(a)),
                 **{p: ("–" if pd.isna(hz.loc[a, p]) else f"{hz.loc[a, p]:.0f}") for p in PRODUCTS},
                 "d": " · ".join(str(int(rb.loc[(a, p), "days_traded"])) if (a, p) in rb.index else "–"
                                 for p in PRODUCTS)}
                for a in ch_areas]
        with st.expander("Furthest delivery traded (months ahead) and days with trades"):
            ui.table(rows, [("m", "Market", False), *[(p, f"{p}, months", True) for p in PRODUCTS],
                            ("d", f"Days traded M · Q · Y (of {int(rb['trade_dates'].iloc[0])})", True)])
        ui.callout("Read with care", "Lead time is to the start of delivery: a Cal-27 trade in December counts as "
                   "under 3 months, though it hedges all of 2027. In thin markets a bar is a few trades, not a "
                   "distribution: check the days traded in the table before reading SE3 or PL.")

    # ------------------------------------------------------------ robustness
    with ui.card("liq_robust"):
        n_days = int(rb["trade_dates"].iloc[0])
        even = rb["even_top5_share"].iloc[0]
        ui.card_header(f"Is the volume steady or a few big days? ({venue_pick})",
                       f"One dot per market; pick the contract type. Up: traded on more of the {n_days} trade dates. "
                       f"Left: less of the volume on the five busiest days (the dashed line, {even:.0%}, is perfectly "
                       "even trading). Top left is a market that trades every day; bottom right one carried by "
                       "a few deals.")
        pick_r = st.segmented_control("Contracts", list(PRODUCTS), default="Year", key="robust_product",
                                      label_visibility="collapsed") or "Year"
        r = rb.xs(pick_r, level="maturity_type").reindex(ch_areas)
        untraded = [a for a in r.index if pd.isna(r.loc[a, "top5_day_share"])]
        r = r.drop(index=untraded)                      # no volume at all: no point to plot
        # SE3 drawn last so it sits on top; markets on the same point share one label ("SE3 · PL")
        r = r.loc[[a for a in r.index if a != "SE3"] + (["SE3"] if "SE3" in r.index else [])]
        name = {a: mlabel(a).split(" ")[0] + ("*" if mlabel(a).endswith("*") and " " in mlabel(a) else "")
                for a in r.index}
        spot = r[["top5_day_share", "share_days_traded"]].round(3).apply(tuple, axis=1)
        label = {}
        for _, grp in spot.groupby(spot):
            members = list(grp.index)
            lead = "SE3" if "SE3" in members else members[0]
            label.update({a: (" · ".join(name[m] for m in members) if a == lead else "") for a in members})
        # dots crowd near 100 %: alternate labels above and below, in x order
        pos = r["top5_day_share"].rank(method="first").map(lambda k: "top center" if k % 2 else "bottom center")
        colours = [ui.area_colour(a) for a in r.index]
        fig = go.Figure(go.Scatter(
            x=r["top5_day_share"], y=r["share_days_traded"], mode="markers+text",
            text=[label[a] for a in r.index], textposition=pos.tolist(),
            textfont=dict(size=12, color=ui.INK), marker=dict(size=14, color=colours, line=dict(width=1.5, color="white")),
            customdata=list(zip([name[a] for a in r.index], r["days_traded"], r["median_daily_mwh"],
                                r["max_day_share"])),
            hovertemplate="Traded on %{customdata[1]} of " + str(n_days) + " days (%{y:.0%})"
                          "<br>Top 5 days: %{x:.0%} of volume<br>Busiest day: %{customdata[3]:.0%}"
                          "<br>Median day: %{customdata[2]:,.0f} MWh<extra>%{customdata[0]}, " + pick_r + "</extra>"))
        fig.add_vline(x=even, line=dict(color=ui.MUTED, dash="dash", width=1),
                      annotation_text="perfectly even", annotation_position="bottom right",
                      annotation_font=dict(size=11, color=ui.MUTED))
        ui.style_fig(fig, 480)
        fig.update_layout(margin=dict(t=24, r=24))
        fig.update_xaxes(range=[0, 1.08], tickformat=".0%", showgrid=True, gridcolor=ui.GRID,
                         title_text=f"Share of {pick_r.lower()}-contract volume on the 5 busiest days",
                         title_font=dict(size=12, color=ui.MUTED))
        fig.update_yaxes(range=[-0.06, 1.1], tickformat=".0%", showgrid=True, gridcolor=ui.GRID,
                         title_text="Trade dates with volume", title_font=dict(size=12, color=ui.MUTED))
        st.plotly_chart(fig, key="robust_scatter", config=ui.CHART_CONFIG)
        if untraded:
            ui.note(", ".join(mlabel(a) for a in untraded) + f" had no {pick_r.lower()}-contract trades on these "
                    "dates and is not plotted.")

        rr = rb.reset_index()
        pc = lambda v: "–" if pd.isna(v) else f"{v:.0%}"
        rows = [{"m": ui.esc(mlabel(x.futures_area)), "p": x.maturity_type, "d": f"{x.days_traded}",
                 "sh": pc(x.share_days_traded), "med": f"{x.median_daily_mwh:,.0f}",
                 "top": pc(x.top5_day_share), "max": pc(x.max_day_share),
                 "est": pc(x.share_settlements_untraded)}
                for x in rr.sort_values(["maturity_type", "futures_area"],
                                        key=lambda c: c.map({v: i for i, v in enumerate([*PRODUCTS, *ch_areas])}))
                .itertuples()]
        with st.expander("Robustness table"):
            ui.table(rows, [("m", "Market", False), ("p", "Contract", False), ("d", "Days traded", True),
                            ("sh", "Share", True), ("med", "Median day (MWh)", True), ("top", "Top 5 days", True),
                            ("max", "Busiest day", True), ("est", "Settlements with no trade", True)])
            ui.note("Settlements with no trade: share of daily settlement prices (all listed contracts) published "
                    "on a day that contract did not trade, so set by the exchange rather than by a deal.")

ui.note(f"Sources: {data.source_name('liquidity')}, {data.source_name('liquidity_volumes')}, "
        f"{data.source_name('liquidity_common_dates')} (built by <code>metrics.futures_liquidity</code>)"
        + (f"; under testing: {data.source_name('churn')}, {data.source_name('term_structure')}, "
           f"{data.source_name('robustness')} (built by <code>metrics.futures_combined</code>, "
           "<code>metrics.futures_churn</code>, <code>metrics.futures_depth</code>; ENTSO-E actual total load)"
           if show_beta else "")
        + ". EEX and Euronext exchange-cleared volume; derived tables only.")
