"""PW04 Gate 2 and futures liquidity dashboard (PW04-CD-01 Part C).

    streamlit run dashboard/app.py

Reads only finished files: the newest of each kind in data/processed/indicators/, the
threshold table config/thresholds_pw04.csv and the KYOS snapshot in data/raw/kyos/.
It computes no indicator itself.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
IND_DIR = ROOT / "data" / "processed" / "indicators"
THRESHOLDS = ROOT / "config" / "thresholds_pw04.csv"
KYOS_FILES = {"SE3": ROOT / "data/raw/kyos/SE/SE3_kyos_monthly.csv",
              "ES": ROOT / "data/raw/kyos/ES/ES_kyos_monthly.csv"}

BENCHMARK = "SE3"
ITALY_REF = "IT-SUD"
COUNTRY_ZONES = ["SE3", "NL", "DE-LU", "ES", "PL", "LT", ITALY_REF]
OTHER_ITALY = ["IT-NORD", "IT-CNOR", "IT-CSUD", "IT-CALA", "IT-SICI", "IT-SARD"]
CRISIS_YEAR = 2022

# Categorical palette (dataviz reference instance), light and dark steps of the same hues.
# Colour follows the zone, never its place in the selection. Slot 8 is shared by the six
# other Italian zones, told apart by dash pattern.
PALETTE = {
    "light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
}
DASHES = ["dot", "dash", "longdash", "dashdot", "longdashdot", "4px,2px,1px,2px"]
SHADE = {"light": "rgba(120,120,120,0.12)", "dark": "rgba(200,200,200,0.10)"}

INDICATORS = {
    # label: (column, axis title, tick format, scale to a share)
    "Capture rate, onshore wind (all hours)": ("capture_rate_wind_onshore", "Capture rate", ".0%", 1.0),
    "Battery 4-hour spread": ("spread_4h_eur_mwh", "EUR/MWh", ",.0f", 1.0),
    "Mean day-ahead price": ("price_mean_eur_mwh", "EUR/MWh", ",.0f", 1.0),
    "Time with a negative price": ("neg_time_share_pct", "Share of time", ".1%", 0.01),
}
VERDICT_LABEL = {"PASS": "✅ PASS", "CONDITIONAL": "⚠️ CONDITIONAL", "FAIL": "❌ FAIL"}
AREA_LABEL = {"DE": "DE", "IT": "IT", "ES": "ES", "NL": "NL", "PL": "PL", "SE3": "SE3",
              "LT": "LT", "NORDIC": "Nordic system (reference)"}
AREA_ORDER = ["DE", "IT", "ES", "NL", "NORDIC", "SE3", "PL", "LT"]
REFERENCES = {"SE3": "EEX SE3 zonal", "NORDIC": "EEX Nordic system",
              "EURONEXT_SE3": "Euronext SE3 EPAD", "EURONEXT_NORDIC": "Euronext Nordic system"}
PRODUCTS = ["Month", "Quarter", "Year"]


# --------------------------------------------------------------------------- #
# Files
# --------------------------------------------------------------------------- #
def newest(pattern: str) -> Path:
    files = sorted(IND_DIR.glob(pattern))
    if not files:
        st.error(f"No file matching {pattern} in {IND_DIR.relative_to(ROOT)}.")
        st.stop()
    return files[-1]


@st.cache_data
def read(path: Path, mtime: float) -> pd.DataFrame:      # mtime: reread when the file changes
    return pd.read_csv(path, keep_default_na=False, na_values=[""])


def load(pattern: str) -> tuple[pd.DataFrame, Path]:
    path = newest(pattern)
    return read(path, path.stat().st_mtime), path


def kyos() -> pd.DataFrame:
    frames = []
    for zone, path in KYOS_FILES.items():
        if path.exists():
            k = read(path, path.stat().st_mtime)
            k = k[k["technology"] == "onshore"]
            frames.append(pd.DataFrame({"zone": zone, "month": k["month"], "value": k["capture_rate_pct"] / 100}))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["zone", "month", "value"])


def source(*parts: str) -> None:
    st.caption("Source: " + " · ".join(parts))


# --------------------------------------------------------------------------- #
# Chart helpers
# --------------------------------------------------------------------------- #
def zone_label(z: str) -> str:
    return f"{z} (Italy's reference zone)" if z == ITALY_REF else z


def zone_style(z: str, mode: str) -> dict:
    colours = PALETTE[mode]
    if z in COUNTRY_ZONES:
        return {"color": colours[COUNTRY_ZONES.index(z)], "dash": "solid"}
    return {"color": colours[7], "dash": DASHES[OTHER_ITALY.index(z)]}


def month_label(m: str) -> str:
    return pd.Period(m, freq="M").strftime("%B %Y")


def line_chart(df: pd.DataFrame, x: str, zones: list[str], col: str, axis: str, fmt: str,
               scale: float, mode: str, shade_2022: bool, yearly: bool, extra: list[go.Scatter]):
    fig = go.Figure()
    for z in zones:
        d = df[df["zone"] == z]
        fig.add_trace(go.Scatter(
            x=d[x], y=d[col] * scale, name=zone_label(z), mode="lines+markers" if yearly else "lines",
            line={"width": 3.5 if z == BENCHMARK else 2, **zone_style(z, mode)}, marker={"size": 8},
            hovertemplate=f"%{{y:{fmt}}}<extra>{z}</extra>"))
    for t in extra:
        fig.add_trace(t)
    if shade_2022:
        lo, hi = ((CRISIS_YEAR - 0.5, CRISIS_YEAR + 0.5) if yearly
                  else (pd.Timestamp(f"{CRISIS_YEAR}-01-01"), pd.Timestamp(f"{CRISIS_YEAR + 1}-01-01")))
        fig.add_vrect(x0=lo, x1=hi, fillcolor=SHADE[mode], line_width=0, layer="below",
                      annotation_text="2022 (crisis year)", annotation_position="top left")
    fig.update_layout(hovermode="x unified", height=460, margin={"l": 10, "r": 10, "t": 30, "b": 10},
                      legend={"orientation": "h", "y": -0.12}, yaxis_title=axis)
    fig.update_yaxes(tickformat=fmt, showgrid=True, gridwidth=1, zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="PW04 Gate 2 and futures liquidity", layout="wide")
mode = "dark" if st.context.theme.type == "dark" else "light"

monthly, monthly_file = load("gate2_monthly_[0-9]*.csv")
yearly, yearly_file = load("gate2_yearly_[0-9]*.csv")
g2v, g2v_file = load("gate2_monthly_verdicts_[0-9]*.csv")
liq, liq_file = load("futures_liquidity_[0-9]*.csv")
lv, lv_file = load("futures_liquidity_verdicts_[0-9]*.csv")
cd, cd_file = load("futures_liquidity_common_dates_[0-9]*.csv")
first, last = monthly["month"].min(), monthly["month"].max()

st.title("Gate 2 and futures liquidity (PW04)")
st.markdown(f"**Data: {month_label(first)} to {month_label(last)}, complete months.** "
            "Gate 2 compares every zone with SE3 month by month. SE3 is always shown.")

with st.sidebar:
    st.header("Settings")
    others = [z for z in COUNTRY_ZONES + OTHER_ITALY if z != BENCHMARK]
    chosen = st.multiselect("Zones (SE3 is always shown)", others, default=COUNTRY_ZONES[1:],
                            format_func=zone_label)
    zones = [BENCHMARK] + chosen
    indicator = st.radio("Indicator", list(INDICATORS))
    view = st.radio("Time step", ["Monthly", "Yearly"], horizontal=True)
    with_2022 = st.toggle("Include 2022 (crisis year)", value=True)
    show_kyos = st.toggle("Show KYOS index (Spain and SE3)", value=True,
                          help="Capture rate, monthly view only")

tab_ind, tab_ver, tab_liq, tab_thr = st.tabs(["Indicators", "Verdicts", "Futures liquidity", "Thresholds"])

# ---- Indicators ------------------------------------------------------------ #
with tab_ind:
    col, axis, fmt, scale = INDICATORS[indicator]
    yearly_view = view == "Yearly"
    if yearly_view:
        df = yearly.copy()
        x = "year"
        part = yearly[yearly["part_year"]].drop_duplicates("year")
    else:
        df = monthly.copy()
        df["date"] = pd.PeriodIndex(df["month"], freq="M").to_timestamp()
        x = "date"
    if not with_2022:
        df.loc[df["year"] == CRISIS_YEAR, col] = float("nan")       # a gap, not a joined line

    extra = []
    kyos_shown = False
    if show_kyos and col == "capture_rate_wind_onshore" and not yearly_view:
        k = kyos()
        k = k[(k["zone"].isin(zones)) & (k["month"] >= first) & (k["month"] <= last)]
        if not with_2022:
            k = k.assign(value=k["value"].where(~k["month"].str.startswith(str(CRISIS_YEAR))))
        for z, g in k.groupby("zone"):
            kyos_shown = True
            extra.append(go.Scatter(
                x=pd.PeriodIndex(g["month"], freq="M").to_timestamp(), y=g["value"],
                name=f"{z}, KYOS index", mode="lines",
                line={"width": 1.5, "dash": "dot", "color": zone_style(z, mode)["color"]},
                opacity=0.8, hovertemplate=f"%{{y:{fmt}}}<extra>{z} KYOS</extra>"))

    st.subheader(f"{indicator}, {view.lower()}")
    fig = line_chart(df, x, zones, col, axis, fmt, scale, mode, with_2022, yearly_view, extra)
    if yearly_view:
        years = sorted(df["year"].unique())
        fig.update_xaxes(tickvals=years, ticktext=[
            f"{y} ({pd.Period(part.set_index('year').loc[y, 'first_month']).strftime('%b')}–"
            f"{pd.Period(part.set_index('year').loc[y, 'last_month']).strftime('%b')})"
            if y in set(part["year"]) else str(y) for y in years])
    st.plotly_chart(fig, width="stretch")

    notes = []
    if yearly_view:
        notes.append("Yearly values are computed over all the hours of the year, not as the mean of the "
                     "months. Reported only: the Gate 2 score uses the months.")
        notes += [f"{r.year} is a part year: {month_label(r.first_month)} to {month_label(r.last_month)}."
                  for r in part.itertuples()]
    if not with_2022:
        notes.append("2022 is excluded: its values are removed and the line has a gap.")
    if kyos_shown:
        both = k.merge(monthly[["zone", "month", col]], on=["zone", "month"]).dropna()
        gaps = ", ".join(f"{z} {(g[col] - g['value']).mean() * 100:+.1f}"
                         for z, g in both.groupby("zone"))
        notes.append("Dotted lines: KYOS Capture Rate Index. KYOS uses its own generation profile and gives "
                     "no revenue in negative-price hours, so it is not the same definition as ours. Our value "
                     f"minus KYOS, mean over the months shown, in points: {gaps}. "
                     f"KYOS snapshot ends {month_label(k['month'].max())}. External check only, not used in any gate.")
    elif show_kyos and col == "capture_rate_wind_onshore" and yearly_view:
        notes.append("KYOS index: monthly view only.")
    notes.append("Click a zone in the legend to hide it; double-click to show it alone. SE3 is the thick line.")
    for n in notes:
        st.caption(n)
    used = yearly_file if yearly_view else monthly_file
    source(f"`{used.name}`", "ENTSO-E day-ahead prices and onshore wind generation"
           + (", KYOS Capture Rate Index (snapshot, `data/raw/kyos/`)" if kyos_shown else ""))

    with st.expander("Data table"):
        cols = ["zone", "year" if yearly_view else "month", col]
        st.dataframe(df[df["zone"].isin(zones)][cols], hide_index=True, width="stretch")

# ---- Verdicts -------------------------------------------------------------- #
with tab_ver:
    crisis = "included" if with_2022 else "excluded"
    st.subheader(f"Gate 2 verdict per zone, 2022 {crisis}")
    st.caption("Scores: 2 pass, 1 conditional, 0 fail, ND not enough data. Gate 2 has no FAIL: "
               "a weak Gate 2 gives CONDITIONAL. Change the 2022 switch in the sidebar.")
    v = g2v[g2v["crisis_2022"] == crisis].copy()
    v["order"] = v["zone"].map({z: i for i, z in enumerate(COUNTRY_ZONES + OTHER_ITALY)})
    v = v.sort_values("order")
    v["zone"] = v["zone"].map(zone_label)
    v["gate2_verdict"] = v["gate2_verdict"].map(VERDICT_LABEL)
    st.table(
        v[["zone", "capture_rate_recent", "capture_rate_historical", "spread_4h_recent",
           "spread_4h_historical", "gate2_verdict", "reason"]].rename(columns={
            "zone": "Zone", "capture_rate_recent": "Capture rate, recent", "capture_rate_historical":
            "Capture rate, historical", "spread_4h_recent": "Spread, recent", "spread_4h_historical":
            "Spread, historical", "gate2_verdict": "Verdict", "reason": "Reason"}).set_index("Zone"))
    source(f"`{g2v_file.name}`", "ENTSO-E", "rules: `docs/methods/gate2-gate4-rules-pw04-draft.md`")

    st.subheader("Futures liquidity verdict (Gate 4 deal breaker), against each SE3 reference")
    thr = read(THRESHOLDS, THRESHOLDS.stat().st_mtime).set_index(["gate", "setting"])["value"]
    st.caption(f"Volume ratio to the reference: score 2 if at least {thr['gate4', 'pass_ratio']}, score 1 if at "
               f"least {thr['gate4', 'conditional_ratio']}, else 0. FAIL if Year and Quarter both score 0. "
               "Which SE3 reference to use is still open (Methodology decision 1). The references are never "
               "combined. A market's volume comes from the reference's exchange when the market trades there, "
               "otherwise from the exchange that lists it, over the trade dates both have. Euronext lots are "
               f"converted to MWh: 1 lot = {thr['gate4', 'euronext_lot_mw']} MW in every delivery hour.")
    boxes = [c for _ in range(2) for c in st.columns(2)]
    for box, (ref, title) in zip(boxes, REFERENCES.items()):
        r = lv[lv["reference"] == ref].copy()
        r["futures_area"] = r["futures_area"].map(AREA_LABEL)
        r["gate4_liquidity_verdict"] = r["gate4_liquidity_verdict"].map(VERDICT_LABEL)
        with box:
            st.markdown(f"**Against {title}**")
            st.table(r[["futures_area", "gate4_liquidity_verdict", "reason"]].rename(columns={
                "futures_area": "Market", "gate4_liquidity_verdict": "Verdict", "reason": "Reason"})
                .set_index("Market"))
    st.caption("Volume ratios by product: see the Futures liquidity tab.")
    source(f"`{lv_file.name}`", "EEX and Euronext exchange data (derived tables only)")

# ---- Futures liquidity ----------------------------------------------------- #
with tab_liq:
    w = liq[(liq["period"] == "window") & (liq["view"] == "all_listed") & (liq["product"] == "Base")]
    first_day, last_day = w["period_first_date"].min(), w["period_last_date"].max()
    with_eu = st.toggle("Add Euronext, on the trade dates both exchanges have", value=False)
    if with_eu:
        bars = cd[(cd["product"] == "Base") & cd["maturity_type"].isin(PRODUCTS)]
        on_euronext = set(bars.loc[bars["source"] == "EURONEXT", "futures_area"])
        exchange = {"EEX": "EEX", "EURONEXT": "Euronext"}
        bars = bars.assign(label=[f"{'Nordic system' if a == 'NORDIC' else a} ({exchange[x]})"
                                  if a in on_euronext else AREA_LABEL[a]
                                  for a, x in zip(bars["futures_area"], bars["source"])])
        span = (f"trade dates {bars['period_first_date'].min()} to {bars['period_last_date'].max()} "
                f"({int(bars['trade_dates'].max())} dates, those with readings from both exchanges)")
        note = ("Each exchange is its own bar; volumes are never added. Euronext lots are converted to MWh "
                "(1 lot = 1 MW in every delivery hour).")
        data_file = cd_file
    else:
        bars = w.assign(label=w["futures_area"].map(AREA_LABEL), source="EEX")
        span = f"whole window {first_day} to {last_day}, EEX only"
        note = "Switch on Euronext above to add LT and the Euronext SE3 and Nordic contracts."
        data_file = liq_file
    st.subheader("Base-load futures volume traded, by product")
    st.caption(f"Total over the {span}, all listed contracts. Products are kept apart. {note} "
               "Log scale: DE trades tens of thousands of times SE3's volume.")
    colours = PALETTE[mode]
    order = {a: i for i, a in enumerate(AREA_ORDER)}
    labels = list(dict.fromkeys(bars.sort_values(["futures_area", "source"], key=lambda c: c.map(order)
                                                 if c.name == "futures_area" else c)["label"]))
    fig = go.Figure()
    for i, p in enumerate(PRODUCTS):
        d = bars[bars["maturity_type"] == p].set_index("label").reindex(labels)
        fig.add_trace(go.Bar(x=labels, y=d["total_mwh"].where(d["total_mwh"] > 0), name=p,
                             marker={"color": colours[i], "line": {"width": 0}, "cornerradius": 4},
                             hovertemplate="%{y:,.0f} MWh<extra>%{x}, " + p + "</extra>"))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.06, height=460,
                      margin={"l": 10, "r": 10, "t": 30, "b": 10}, legend={"orientation": "h", "y": -0.12},
                      yaxis_title="MWh traded (log scale)")
    fig.update_yaxes(type="log", tickformat="~s")
    st.plotly_chart(fig, width="stretch")
    no_trade = [f"{l}, {p}" for l, p, v in zip(bars["label"], bars["maturity_type"], bars["total_mwh"]) if v == 0]
    if no_trade:
        st.caption("No bar where nothing traded: " + "; ".join(no_trade) + ".")
    source(f"`{data_file.name}`", "EEX" + (" and Euronext" if with_eu else "") + " exchange-cleared volume")
    st.info("Exchange-cleared volume is not total liquidity. Much hedging is bilateral (OTC) and shows "
            "in neither exchange. A low number can mean bilateral trading, not an illiquid market.")

    st.subheader("Ratio to SE3, by product")
    label = st.radio("SE3 reference", list(REFERENCES.values()), horizontal=True)
    ref = next(k for k, v in REFERENCES.items() if v == label)
    r = lv[lv["reference"] == ref].set_index("futures_area")
    r = r.reindex([a for a in AREA_ORDER if a in r.index])
    t = r[[f"ratio_{p.lower()}" for p in PRODUCTS]].map(lambda x: "ND" if pd.isna(x) else f"{x:,.3f}")
    t.columns = PRODUCTS
    t["Volume from"] = r["volume_source"].str.title()
    t.index = pd.Index([AREA_LABEL[a] for a in t.index], name="Market")
    st.table(t)
    source(f"`{lv_file.name}`", "EEX and Euronext exchange-cleared volume")
    with st.expander("Data table"):
        cols = ["source", "futures_area", "maturity_type", "total_mwh", "days_traded", "trade_dates"]
        st.dataframe(bars[cols + ["max_trades"] if with_eu else cols], hide_index=True, width="stretch")
        if with_eu:
            st.caption("max_trades: lots traded. Each trade is at least one lot, so there were at most this many "
                       "trades. Neither exchange publishes trade counts for free.")

# ---- Thresholds ------------------------------------------------------------ #
with tab_thr:
    st.subheader("Threshold table used by the verdicts")
    st.caption("The verdicts read every rule value from this one table. 'working' = a working value, "
               "not yet decided by Methodology. A change here and a rerun changes the verdicts.")
    thr = read(THRESHOLDS, THRESHOLDS.stat().st_mtime)
    st.table(thr.set_index("setting"))
    source("`config/thresholds_pw04.csv`")
