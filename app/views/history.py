"""Page 3 · Historical indicators (Methodology & Validation tables).

Filter bar on top (indicator, zones, period, day / week / month resolution, view,
SE3 on or off); KPI tiles for the zone in focus over the chosen period; the main
line chart (every zone in its flag colour, SE3 Swedish blue, up to four comparison zones in fixed
palette order); the definition and formula of the chosen indicator; an optional
negative-price chart; a summary table.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, ui

INDICATORS = {
    "Wind capture rate": ("capture_rate_wind_onshore", "", 3,
                          "Onshore wind, all hours. The Gate 2 indicator (PW04).", True),
    "Day-ahead price": ("price_mean_eur_mwh", " €/MWh", 1, "Monthly mean day-ahead price.", None),
    "Battery 4-hour spread": ("spread_4h_eur_mwh", " €/MWh", 1,
                              "Mean daily 4-hour spread, native step (15 minutes from October 2025).", True),
    "Negative & zero prices": ("neg_time_share_pct", "%", 1,
                               "Share of time with a day-ahead price below zero.", False),
    "Onshore wind energy": ("energy_wind_onshore_gwh", " GWh", 0, "Monthly onshore wind generation.", None),
}
# Two tiers: the Gate 2 indicators that are scored, then the market context that explains them
# (price level -> negative and zero prices -> wind volume). Reported-only indicators feed no gate.
PRIMARY = {"Wind capture rate": "mandatory", "Battery 4-hour spread": "scored"}
CONTEXT = ["Day-ahead price", "Negative & zero prices", "Onshore wind energy"]
NEG_LABEL = "Negative & zero prices"
# (threshold, wind-weighted) -> column variant of the merged negative / zero price indicator.
NEG_VARIANTS = {
    ("P < 0", False): ("neg_time_share_pct", "%", 1, "Share of time with a day-ahead price below zero.", False),
    ("P ≤ 0", False): ("nonpos_time_share_pct", "%", 1, "Share of time with a day-ahead price at or below "
                       "zero.", False),
    ("P < 0", True): ("wind_share_neg_pct", "%", 1, "Share of onshore wind energy produced in hours with a "
                      "day-ahead price below zero.", False),
    ("P ≤ 0", True): ("wind_share_nonpos_pct", "%", 1, "Share of onshore wind energy produced in hours with a "
                      "day-ahead price at or below zero.", False),
}
CAPTURE_LABEL = "Wind capture rate"
# Variant behind the "Non-negative hours" switch of the capture rate.
NONNEG = ("capture_rate_nonneg_wind_onshore", "", 3, "Onshore wind, hours with a price ≥ 0 only. Used for the "
          "PPA strike.", True)
# Resolution -> (table, rolling window = 12 months in that unit, singular noun, date format)
RESOLUTIONS = {
    "Day": ("daily", 365, "day", "%Y-%m-%d"),
    "Week": ("weekly", 52, "week", "week of %Y-%m-%d"),
    "Month": ("monthly", 12, "month", "%Y-%m"),
    "Year": ("yearly", 1, "year", "%Y"),
}
KYOS_INDICATORS = ("capture_rate_wind_onshore", "capture_rate_nonneg_wind_onshore")
# Indicators where "Margin vs SE3" = (x_zone / x_SE3 - 1) x 100 is meaningful: the two Gate 2
# indicators (PW04), both ratio-scale, positive, and away from zero. Not for the price level (a higher
# price is neither better nor worse, and SE3 months near 7 EUR/MWh blow the ratio up), the negative-price
# share (SE3 is 0 % in 48 months: division by zero) or wind energy (a ratio of zone sizes, not performance).
MARGIN_OK = {"capture_rate_wind_onshore", "capture_rate_nonneg_wind_onshore", "spread_4h_eur_mwh"}
GATE2_TOL = {"capture_rate_wind_onshore": 2.0, "spread_4h_eur_mwh": 0.0}   # metrics.gate2_monthly tolerances
ROLLING_MIN_SHARE = 0.75    # a rolling mean is shown when 75 % of its window has values [choice]

# Definition, formula (LaTeX) and validity rule of each indicator. One period T is a local
# (CET/CEST) day, ISO week (Monday to Sunday) or calendar month; the same rules apply to all three.
_CR_SYMBOLS = (r"g_h = \max(\text{onshore wind generation}_h,\,0)\ \text{[MW]},\quad "
               r"P_h = \text{day-ahead price}_h\ \text{[€/MWh]}")
DOCS = {
    "capture_rate_wind_onshore": dict(
        definition="Value of one MWh of onshore wind relative to one MWh of baseload in the same period: the "
                   "generation-weighted price divided by the plain average price. Below 1 means wind sells for "
                   "less than baseload (cannibalisation).",
        formula=r"CR_T = \dfrac{\sum_{h \in T} g_h P_h \,\big/\, \sum_{h \in T} g_h}"
                r"{\frac{1}{N_T}\sum_{h \in T} P_h}",
        symbols=_CR_SYMBOLS + r",\quad h \in T:\ \text{hours of the period with both price and generation}",
        validity="Empty when fewer than 98 % of the period's hours have both price and wind, or when the "
                 "baseload |mean price| is below 5 €/MWh (the ratio becomes unstable)."),
    "capture_rate_nonneg_wind_onshore": dict(
        definition="Same as the capture rate, but the wind's capture price counts only hours with a price at "
                   "or above zero (the PPA strike basis: no payment in negative hours). The denominator stays "
                   "the all-hours baseload.",
        formula=r"CR^{\geq 0}_T = \dfrac{\sum_{h \in T,\,P_h \geq 0} g_h P_h \,\big/\, "
                r"\sum_{h \in T,\,P_h \geq 0} g_h}{\frac{1}{N_T}\sum_{h \in T} P_h}",
        symbols=_CR_SYMBOLS,
        validity="Same rules as the all-hours capture rate (98 % of hours, |baseload| ≥ 5 €/MWh)."),
    "price_mean_eur_mwh": dict(
        definition="Plain (time-weighted) average day-ahead price of the period: the baseload price.",
        formula=r"\bar{P}_T = \dfrac{1}{N_T}\sum_{h \in T} P_h",
        symbols=r"P_h = \text{hourly day-ahead price [€/MWh]},\quad N_T = \text{hours with a price}",
        validity="Empty when fewer than 98 % of the period's hours have a price."),
    "spread_4h_eur_mwh": dict(
        definition="Battery proxy: on each delivery day, the average of the 4 most expensive hours minus the "
                   "average of the 4 cheapest hours (what a 4-hour battery could earn per MWh with one perfect "
                   "cycle). The period value is the mean over its days. Native step: hourly, 15 minutes from "
                   "October 2025 (k = 16 quarter-hours).",
        formula=r"S_d = \dfrac{1}{k}\sum_{i=1}^{k} P^{\downarrow}_{d,i} - \dfrac{1}{k}\sum_{i=1}^{k} "
                r"P^{\uparrow}_{d,i},\qquad S_T = \dfrac{1}{|D_T|}\sum_{d \in D_T} S_d",
        symbols=r"P^{\downarrow}_{d,i}, P^{\uparrow}_{d,i} = \text{day } d\text{'s prices sorted high-to-low, "
                r"low-to-high},\quad k = 4\,\text{h} / \text{step}",
        validity="A day counts only with a single step and every slot priced. A week or month needs a valid "
                 "spread on at least 90 % of its days."),
    "neg_time_share_pct": dict(
        definition="Share of the period's time with a day-ahead price strictly below zero, on the native "
                   "step (hours, or quarter-hours from October 2025).",
        formula=r"NEG_T = \dfrac{\sum_{i \in T,\,P_i < 0} \Delta t_i}{\sum_{i \in T} \Delta t_i} "
                r"\times 100\ \%",
        symbols=r"\Delta t_i = \text{length of price step } i\ \text{(1 h or 0.25 h)}",
        validity="Empty when fewer than 98 % of the period's hours have a price."),
    "nonpos_time_share_pct": dict(
        definition="Share of the period's time with a day-ahead price at or below zero, on the native step. "
                   "Equals the negative-price share plus the zero-price share. Needed where prices stop at 0 "
                   "(Italy has a 0 €/MWh floor, so its negative share is always 0 %) or cluster at 0 (Spain). "
                   "A protection clause written as P < 0 does not cover zero-price hours, in which Flower still "
                   "pays the full PPA price (findings log 1.3, 3.1). Reported only, not in any gate.",
        formula=r"NP_T = \dfrac{\sum_{i \in T,\,P_i \leq 0} \Delta t_i}{\sum_{i \in T} \Delta t_i} "
                r"\times 100\ \%",
        symbols=r"\Delta t_i = \text{length of price step } i\ \text{(1 h or 0.25 h)}",
        validity="Empty when fewer than 98 % of the period's hours have a price."),
    "wind_share_neg_pct": dict(
        definition="Share of the period's onshore wind energy produced in hours with a day-ahead price below "
                   "zero: the wind volume that falls into the hours covered by the negative price protection "
                   "clause. Reported only, not in any gate.",
        formula=r"W^{<0}_T = \dfrac{\sum_{h \in T,\,P_h < 0} g_h}{\sum_{h \in T} g_h} \times 100\ \%",
        symbols=_CR_SYMBOLS + r",\quad h \in T:\ \text{hours with both price and generation}",
        validity="Empty when fewer than 98 % of the period's hours have both price and wind."),
    "wind_share_nonpos_pct": dict(
        definition="Share of the period's onshore wind energy produced in hours with a day-ahead price at or "
                   "below zero: how much of the wind volume falls into worthless hours. Closer to Flower's "
                   "exposure than the time share, because it counts only the hours in which the wind blows. "
                   "Reported only, not in any gate.",
        formula=r"W^{\leq 0}_T = \dfrac{\sum_{h \in T,\,P_h \leq 0} g_h}{\sum_{h \in T} g_h} "
                r"\times 100\ \%",
        symbols=_CR_SYMBOLS + r",\quad h \in T:\ \text{hours with both price and generation}",
        validity="Empty when fewer than 98 % of the period's hours have both price and wind."),
    "energy_wind_onshore_gwh": dict(
        definition="Total onshore wind generation in the period (a sum, not an average: a week holds about a "
                   "quarter of a month's energy, a day about a thirtieth).",
        formula=r"E_T = \dfrac{1}{1000}\sum_{h \in T} g_h \times 1\,\text{h}\ \ \text{[GWh]}",
        symbols=r"g_h = \max(\text{onshore wind generation}_h,\,0)\ \text{[MW]}",
        validity="Empty when fewer than 98 % of the period's hours have both price and wind."),
}

CRISIS_BAND = ("2022-01-01", "2022-12-31")      # shaded on every chart: the 2022 energy crisis

ui.page_header(
    "Evidence by gate / Historical indicators",
    "Historical indicators",
    "Methodology & Validation indicators since 2019 by day, week, month or year, one zone in focus against SE3.",
)

_daily = data.load("daily")
dmin, dmax = _daily["date"].min().date(), _daily["date"].max().date()   # same bounds at every resolution

# Deep link from the Gate 2 verdicts page (?zone=NL&crisis=excluded): open the evidence behind the
# verdict, i.e. the monthly capture-rate margin against SE3 over all months, once, then drop the link.
if "zone" in st.query_params:
    _z = st.query_params["zone"]
    if _z in data.ZONE_ORDER and _z != data.BENCHMARK:
        st.session_state.hist_focus = _z
    st.session_state.update(hist_ind="Wind capture rate", ind_primary="Wind capture rate", ind_context=None,
                            hist_res="Month", hist_view="Margin vs SE3", hist_period=(dmin, dmax),
                            hist_ex22=st.query_params.get("crisis") == "excluded")
    st.query_params.clear()

# ------------------------------------------------------------------ filters
# Three rows: (1) the indicator, as a tab bar; (2) what to look at, shared by every indicator (zones,
# period, resolution); (3) how to show it, with only the options that mean something for this indicator.
NEG_PANEL_FOR = {"capture_rate_wind_onshore", "price_mean_eur_mwh", "spread_4h_eur_mwh"}   # price-driven
NO_CRISIS_SWITCH = {"energy_wind_onshore_gwh"}      # the 2022 crisis is a price event; wind volume is not affected

st.session_state.setdefault("hist_ind", CAPTURE_LABEL)
# Re-seed the two widgets from the stored choice (Streamlit drops widget state when the page is left).
st.session_state.setdefault("ind_primary", st.session_state.hist_ind if st.session_state.hist_ind in PRIMARY else None)
st.session_state.setdefault("ind_context", st.session_state.hist_ind if st.session_state.hist_ind in CONTEXT else None)


def _pick(src: str, other: str) -> None:
    """One choice across both rows: picking in one row clears the other; clicking the active one keeps it."""
    v = st.session_state[src]
    if v is None:
        st.session_state[src] = st.session_state.hist_ind
    else:
        st.session_state.hist_ind = v
        st.session_state[other] = None


with st.container(key="filters_indicator"):
    st.segmented_control("Gate 2 indicators · scored", list(PRIMARY), key="ind_primary", width="stretch",
                         format_func=lambda k: f"{k} · {PRIMARY[k]}", on_change=_pick, args=("ind_primary", "ind_context"),
                         help="The indicators the Gate 2 verdict is scored on (PW04): the capture rate is mandatory, "
                              "the spread can only pull the verdict to Conditional.")
    st.segmented_control("Market context · reported only, explains the scores", CONTEXT, key="ind_context",
                         on_change=_pick, args=("ind_context", "ind_primary"),
                         help="Not scored. Price level (the capture rate's denominator), negative and zero prices "
                              "(what pulls the capture rate down) and wind volume.")
    ind_label = st.session_state.hist_ind
    base_col = INDICATORS[ind_label][0]

with st.container(key="filters_history"):

    c2, c3, c4, c5 = st.columns([2.4, 3, 3.6, 3], vertical_alignment="bottom")
    _zones = [z for z in data.ZONE_ORDER if z != data.BENCHMARK]
    st.session_state.setdefault("hist_focus", _zones[1])
    focus = c2.selectbox("Zone in focus", _zones, key="hist_focus",
                         format_func=data.zone_label)
    others = c3.multiselect("Compare with (up to 4)",
                            [z for z in data.ZONE_ORDER if z not in (focus, data.BENCHMARK)], max_selections=4)
    st.session_state.setdefault("hist_res", "Month")
    res = c5.segmented_control("Resolution", list(RESOLUTIONS), key="hist_res", required=True, width="stretch",
                               help="Each indicator recomputed on local days, ISO weeks (Monday to Sunday), "
                                    "calendar months or calendar years, with the same validity rules. Years are "
                                    "computed over all their hours, not as a mean of months; reported only.")
    table_kind, window, noun, date_fmt = RESOLUTIONS[res]
    # Period: a calendar at day resolution, a slider otherwise; the chosen range is kept across both.
    period = st.session_state.get("hist_period", (dmin, dmax))
    if res == "Day":
        picked = c4.date_input("Period", value=period, min_value=dmin, max_value=dmax, format="YYYY-MM-DD")
        if len(picked) == 2:
            st.session_state["hist_period"] = tuple(picked)
            start, end = picked
        else:                                  # only the first date clicked so far: keep the stored range
            start, end = (picked[0], period[1]) if picked else period
    else:
        # Slider that moves in whole periods of the chosen resolution (weeks, months or years).
        freq, lab = {"Week": ("W", "%Y-%m-%d"), "Month": ("M", "%Y-%m"), "Year": ("Y", "%Y")}[res]
        opts = sorted(d.date() for d in data.load(table_kind)["date"].unique())
        snap = lambda day: max([o for o in opts if o <= day], default=opts[0])   # period containing `day`
        a, b = snap(period[0]), snap(period[1])
        a, b = c4.select_slider(
            "Period", options=opts, value=(a, max(a, b)), format_func=lambda o: o.strftime(lab),
            help="Moves in whole periods of the chosen resolution; week labels are the Monday the week starts on.")
        # Keep the range as calendar days (start of the first period, end of the last) for the other resolutions.
        start, end = a, min(pd.Period(b, freq=freq).end_time.date(), dmax)
        st.session_state["hist_period"] = (start, end)

    # Row 3: display options. Hidden options fall back to their neutral value.
    nonneg, thr, wind_w, view, show_kyos, exclude_2022, smooth = (False, "P < 0", False, "Values", False, False,
                                                                   False)
    margin_ok = base_col in MARGIN_OK
    # One line, never wrapped: at Month with the capture rate this row holds six controls. If the window is
    # too narrow it scrolls sideways instead of breaking into two lines.
    st.html("<style>.st-key-hist_opts{flex-wrap:nowrap !important; overflow-x:auto; white-space:nowrap}</style>")
    with st.container(horizontal=True, gap="small", vertical_alignment="center", key="hist_opts"):
        if margin_ok:
            st.session_state.setdefault("hist_view", "Values")
            view = st.segmented_control("View", ["Values", "Margin vs SE3"], key="hist_view", required=True,
                                        label_visibility="collapsed",
                                        help="Margin = (zone / SE3 in the same period − 1) × 100, as in the PW04 "
                                             "Gate 2 comparison. Offered only for the capture rate and the 4-hour "
                                             "spread.")
        if ind_label == NEG_LABEL:
            thr = st.segmented_control("Threshold", ["P < 0", "P ≤ 0"], default="P < 0", required=True,
                                       label_visibility="collapsed")
            wind_w = st.toggle("Wind-weighted", help="Share of onshore wind energy produced in those hours, instead "
                                                     "of the share of time.")
        if ind_label == CAPTURE_LABEL:
            nonneg = st.toggle("Non-negative hours", help="Capture price over hours with a price ≥ 0 only (the PPA "
                                                          "strike basis). Off: all hours, the Gate 2 indicator.")
            if res == "Month":
                show_kyos = st.toggle("KYOS index", value=True,
                                      help="Dotted lines: KYOS Capture Rate Index, onshore wind. **Only valid at "
                                           "Month resolution**, in the Values view and without the 12-month "
                                           "mean, because KYOS publishes monthly values only. An external check, "
                                           "not used in any gate.")
        show_se3 = st.toggle("SE3", value=True, help="Show the SE3 benchmark line (in the margin view: the SE3 = 0 "
                                                     "reference line) and its rows in the tables.")
        if res != "Year":
            smooth = st.toggle("12-month mean", help="Rolling mean over the last 12 months (365 days, 52 weeks or "
                                                     "12 months), shown when at least 75 % of them have values.")
        if base_col not in NO_CRISIS_SWITCH:
            st.session_state.setdefault("hist_ex22", False)
            exclude_2022 = st.toggle("Exclude 2022", key="hist_ex22",
                                     help="Drops every period of 2022 (PW04 crisis switch). Also switches the "
                                          "Gate 2 verdict above to its crisis-excluded version.")

col, unit, digits, desc, higher_better = (NONNEG if nonneg else NEG_VARIANTS[(thr, wind_w)] if ind_label == NEG_LABEL
                                         else INDICATORS[ind_label])
title = ind_label + (", non-negative hours" if nonneg else (", all hours" if ind_label == CAPTURE_LABEL else ""))
if ind_label == NEG_LABEL:
    title += f", {thr}, " + ("share of wind energy" if wind_w else "share of time")
m = data.load(table_kind)
d = m[(m["date"] >= pd.Timestamp(start)) & (m["date"] <= pd.Timestamp(end))].copy()
if exclude_2022:
    d.loc[d["year"] == data.CRISIS_YEAR, list(dict.fromkeys([v[0] for v in INDICATORS.values()] + [NONNEG[0]]
                                       + [v[0] for v in NEG_VARIANTS.values()]
                                       + [c for c in d.columns if c.endswith("_low_coverage")]))] = float("nan")
if res == "Year":
    smooth = False                         # a 12-month mean of yearly values is the value itself

raw = d.pivot(index="date", columns="zone", values=col)
margin = view != "Values" and margin_ok
bench = raw[data.BENCHMARK].where(raw[data.BENCHMARK].abs() > 1e-9)   # no margin where SE3 is 0
marg = (raw.div(bench, axis=0) - 1) * 100                              # margin vs SE3, every zone, unsmoothed
wide = marg.copy() if margin else raw.copy()
# Periods that fail the 98 % rule for wind (metrics.gate2_monthly.WIND_COLUMNS): the table's reported-only
# `<column>_low_coverage` value, drawn as hollow markers in the gap and left out of every figure below.
# Not with the 12-month mean, whose line is not the period's own value.
low_col = f"{col}_low_coverage"
low = None
if low_col in d.columns and not smooth:
    low_raw = d.pivot(index="date", columns="zone", values=low_col)
    low = ((low_raw.div(bench, axis=0) - 1) * 100) if margin else low_raw
    low = low.dropna(how="all")
    cov = d.pivot(index="date", columns="zone", values="coverage_wind_pct")
val_unit, val_digits = unit, digits
if margin:
    unit, digits = "%", 1
if smooth:
    wide = wide.rolling(window, min_periods=int(window * ROLLING_MIN_SHARE)).mean()
neg = d.pivot(index="date", columns="zone", values="neg_time_share_pct")
nonpos = d.pivot(index="date", columns="zone", values="nonpos_time_share_pct")
colors = {z: ui.zone_colour(z) for z in [focus, data.BENCHMARK] + others}   # flag colours, fixed per zone

# ------------------------------------------------------------ Gate 2 verdict
G2_KEY = {"capture_rate_wind_onshore": "capture_rate", "spread_4h_eur_mwh": "spread_4h"}
if ind_label in PRIMARY:
    crisis = "excluded" if exclude_2022 else "included"
    vz = data.load("monthly_verdicts")
    vz = vz[(vz["zone"] == focus) & (vz["crisis_2022"] == crisis)]
    if len(vz):
        r = vz.iloc[0]
        cmp = data.load("monthly_vs_se3")
        key = G2_KEY[base_col]
        win = cmp[(cmp["zone"] == focus) & (cmp["crisis_2022"] == crisis) & (cmp["indicator"] == key)
                  ].set_index("window")
        tol = float(data._rule("gate2", f"tolerance_{'capture_rate' if key == 'capture_rate' else 'spread'}"))
        p2, p1 = float(data._rule("gate2", "pass_share")), float(data._rule("gate2", "conditional_share"))
        shares = " · ".join(
            f"{w} {int(round(win.loc[w, 'share_at_least_as_good'] * win.loc[w, 'n_months']))} of "
            f"{int(win.loc[w, 'n_months'])} ({ui.pct(win.loc[w, 'share_at_least_as_good'], 0)})"
            for w in ("recent", "historical") if w in win.index)
        with st.container(key="card_g2_verdict"):
            st.markdown(
                f"**{ui.esc(focus)} · Gate 2** {ui.badge(r.gate2_verdict)}"
                f"&nbsp;&nbsp; Capture rate: recent {ui.score_badge(r.capture_rate_recent)} historical "
                f"{ui.score_badge(r.capture_rate_historical)}"
                f"&nbsp;&nbsp; Spread: recent {ui.score_badge(r.spread_4h_recent)} historical "
                f"{ui.score_badge(r.spread_4h_historical)}", unsafe_allow_html=True)
            st.caption(
                f"{'Capture rate (all hours)' if key == 'capture_rate' else '4-hour spread'}: months at least as "
                f"good as SE3 (margin ≥ {f"−{tol:g}" if tol else "0"} %): {shares}. Score 2 needs {p2:.0%}, 1 needs {p1:.0%}. "
                f"Recent = last {data.RECENT_MONTHS} complete months; 2022 {crisis}."
                + (" The non-negative switch is on: Gate 2 scores the all-hours capture rate." if nonneg else "")
                + (f" Italy is screened on {data.it_reference_zone()}." if focus.startswith("IT-")
                   and focus != data.it_reference_zone() else "")
                + f" Reason: {r.reason}.")
            st.page_link(ui.PAGE_VERDICTS, label="All countries: Screening summary", icon=":material/fact_check:")

# --------------------------------------------------------------------- KPIs
fs, bs = raw[focus].dropna(), raw[data.BENCHMARK].dropna()
both = raw[[focus, data.BENCHMARK]].dropna()
dcolor = "normal" if higher_better else ("inverse" if higher_better is False else "off")
k1, k2, k3, k4 = st.columns(4)
def sgn(x) -> str:
    return "n/a" if ui.is_missing(x) else f"{x:+.1f}%"


if margin:
    fm = marg[focus].dropna()                  # same months as `both`: zone and SE3 both valid
    with k1:
        last = fm.index.max() if len(fm) else None
        ui.kpi("latest", f"{focus} · latest margin vs SE3" + (f" ({last.strftime(date_fmt)})" if last is not None
                                                              else ""),
               sgn(fm.iloc[-1]) if len(fm) else "n/a",
               (f"{ui.num(raw.loc[last, focus], val_digits)} vs {ui.num(raw.loc[last, data.BENCHMARK], val_digits)}"
                f"{val_unit}" if len(fm) else None), delta_color="off", delta_description="zone vs SE3")
    with k2:
        # Median, not mean: months where SE3 is near zero (e.g. SE3 spread 12.5 EUR/MWh in 2024-08) inflate
        # single margins to several hundred % and pull the mean up (findings log 2.3).
        ui.kpi("mean", f"{focus} · median margin vs SE3", sgn(fm.median()) if len(fm) else "n/a",
               f"mean {sgn(fm.mean())}, skewed by {noun}s with SE3 near zero" if len(fm) else None,
               delta_color="off")
    with k3:
        share = (fm >= 0).mean() if len(fm) else None
        tol = GATE2_TOL.get(col)
        gate = (f"; Gate 2 counts ≥ −{tol:g} %: {ui.pct((fm >= -tol).mean(), 0)}"
                if tol and res == "Month" and len(fm) else "")
        ui.kpi("ge", f"{noun.capitalize()}s with margin ≥ 0", ui.pct(share, 0) if share is not None else "n/a",
               f"{int((fm >= 0).sum())} of {len(fm)} {noun}s{gate}" if len(fm) else None, delta_color="off")
    with k4:
        ui.kpi("range", f"{focus} · margin range in period",
               f"{sgn(fm.min())} – {sgn(fm.max())}", f"{len(fm)} valid {noun}s",
               delta_color="off")
else:
    with k1:
        last = fs.index.max() if len(fs) else None
        ui.kpi("latest", f"{focus} · latest {noun}" + (f" ({last.strftime(date_fmt)})" if last is not None else ""),
               ui.num(fs.iloc[-1], digits) + unit if len(fs) else "n/a",
               (f"{fs.iloc[-1] - raw.loc[last, data.BENCHMARK]:+.{digits}f}" if len(fs) and
                not ui.is_missing(raw.loc[last, data.BENCHMARK]) else None),
               delta_color=dcolor, delta_description=f"vs SE3 same {noun}")
    with k2:
        ui.kpi("mean", f"{focus} · period mean", ui.num(fs.mean(), digits) + unit,
               f"{fs.mean() - bs.mean():+.{digits}f}" if len(fs) and len(bs) else None, delta_color=dcolor,
               delta_description=f"vs SE3 {ui.num(bs.mean(), digits)}{unit}")
    with k3:
        share = (both[focus] >= both[data.BENCHMARK]).mean() if len(both) else None
        ui.kpi("ge", f"{noun.capitalize()}s at or above SE3", ui.pct(share, 0) if share is not None else "n/a",
               f"{int((both[focus] >= both[data.BENCHMARK]).sum())} of {len(both)} {noun}s" if len(both) else None,
               delta_color="off")
    with k4:
        ui.kpi("range", f"{focus} · range in period", f"{ui.num(fs.min(), digits)} – {ui.num(fs.max(), digits)}",
               f"{len(fs)} valid {noun}s", delta_color="off")

# --------------------------------------------------------------- definition
with st.expander("Definition & formula", expanded=True, icon=":material/function:"):
    doc = DOCS[col]
    ui.card_header(title, doc["definition"])
    st.latex(doc["formula"])
    st.latex(doc["symbols"])
    st.caption(f"**Period T** = one local (CET/CEST) {noun} at the current resolution. **Validity:** "
               + doc["validity"])
    if margin:
        st.latex(r"\text{Margin}_{z,T} = \left(\dfrac{x_{z,T}}{x_{\mathrm{SE3},T}} - 1\right) \times 100\ \%")
    if smooth:
        st.latex(rf"\tilde{{x}}_T = \dfrac{{1}}{{W}}\sum_{{j=0}}^{{W-1}} x_{{T-j}},\qquad W = {window}\ "
                 rf"\text{{{noun}s}}")

# ------------------------------------------------------- coverage warning
# ENTSO-E onshore wind against national statistics, 2024 (docs/sources/entsoe-vs-national-generation.md).
# Only NL is far off: much Dutch onshore wind is connected to regional (DSO) grids that the
# ENTSO-E per-type series does not fully include. The other six countries are within about 10 %.
shown = {focus, *others} | ({data.BENCHMARK} if show_se3 else set())
if "NL" in shown and col == "energy_wind_onshore_gwh":
    ui.callout("NL data gap", "ENTSO-E reports only about <b>40 %</b> of Dutch onshore wind (2024: 7.7 TWh, against "
               "about 18 TWh in CBS national statistics), and the share it covers has changed over the years. "
               "Do not compare NL GWh levels or trends with other zones. The other six countries match their "
               "national statistics within about 10 % (2023–2025).")
elif "NL" in shown and col in KYOS_INDICATORS:
    ui.callout("NL data note", "NL capture rates use the ENTSO-E onshore wind series, which covers only about 40 % "
               "of Dutch onshore wind. The rate holds if the covered parks share the hourly profile of the whole "
               "fleet; this is assumed, not checked.")

# --------------------------------------------------------------------- chart
def crisis_band(fig: go.Figure) -> None:
    """Shade 2022 (energy crisis) when it is inside the period shown."""
    a, b = (pd.Timestamp(x) for x in CRISIS_BAND)
    if pd.Timestamp(start) <= b and pd.Timestamp(end) >= a:
        fig.add_vrect(x0=max(a, pd.Timestamp(start)), x1=min(b, pd.Timestamp(end)), fillcolor="#F1F3F7", opacity=1,
                      line_width=0, layer="below", annotation_text="2022 energy crisis"
                      + (" (excluded)" if exclude_2022 else ""), annotation_position="top left",
                      annotation_font=dict(size=10, color=ui.MUTED))


with ui.card("history_chart"):
    ui.card_header(title + (" · margin against SE3, %" if margin else (f", {unit.strip()}" if unit.strip()
                                                                            else "")),
                   f"{res} values. " + desc + f" Gaps are {noun}s that fail a validity rule (see the "
                   "definition above).")
    fig = go.Figure()
    crisis_band(fig)
    order = others + ([data.BENCHMARK] if show_se3 and not margin else []) + [focus]   # focus on top
    # Italian zones share the green family: with two or more on the chart, each also gets its own dash.
    italian_dash = sum(z.startswith("IT-") for z in order) > 1
    hover_series, hover_colours, hover_dashes = {}, {}, {}
    for z in order:
        s = wide.get(z)
        if s is None:
            continue
        hover_series[z], hover_colours[z] = s, colors[z]
        hover_dashes[z] = "dash" if italian_dash and ui.zone_dash(z) != "solid" else "solid"
        fig.add_trace(go.Scatter(
            x=s.index, y=s, name=z, mode="lines",
            line=dict(color=colors[z], width=(2.4 if z == focus else 2) * (0.6 if res == "Day" else 1),
                      dash=ui.zone_dash(z) if italian_dash else "solid"),
            hovertemplate=f"{z}: %{{y:.{digits}f}}{unit}<extra></extra>"))
        ls = low.get(z) if low is not None else None
        if ls is not None and ls.notna().any():
            ls = ls.dropna()
            hover_series[f"{z} · low coverage"] = ls
            hover_colours[f"{z} · low coverage"] = colors[z]
            hover_dashes[f"{z} · low coverage"] = "dot"
            fig.add_trace(go.Scatter(
                x=ls.index, y=ls, name=f"{z} · low coverage", mode="markers", showlegend=False,
                marker=dict(symbol="circle-open", size=9, color=colors[z], line=dict(width=2))))
        last_valid = s.dropna()
        if len(last_valid):
            fig.add_annotation(x=last_valid.index[-1], y=last_valid.iloc[-1], text=f" {z}", showarrow=False,
                               xanchor="left", font=dict(color=ui.INK, size=11))
    kyos_note = None
    if show_kyos and col in KYOS_INDICATORS:
        if res != "Month" or margin or smooth:
            kyos_note = "KYOS index: shown only for monthly values without the 12-month mean (KYOS is monthly)."
        else:
            kz = [z for z in order if z in wide]
            k = data.kyos(kz)
            k = k[(k["date"] >= pd.Timestamp(start)) & (k["date"] <= pd.Timestamp(end))
                  & (k["date"] <= raw.index.max())]
            if exclude_2022:
                k = k.assign(value=k["value"].where(k["date"].dt.year != data.CRISIS_YEAR))
            for z, g in k.groupby("zone"):
                hover_series[f"{z} · KYOS"] = g.set_index("date")["value"]
                hover_colours[f"{z} · KYOS"] = colors[z]
                hover_dashes[f"{z} · KYOS"] = "dot"
                fig.add_trace(go.Scatter(
                    x=g["date"], y=g["value"], name=f"{z} · KYOS", mode="lines",
                    line=dict(color=colors[z], width=1.4, dash="dot"), opacity=0.85,
                    hovertemplate=f"{z} KYOS: %{{y:.{digits}f}}<extra></extra>"))
            if len(k):
                ours = raw.stack().rename("ours").reset_index()
                both_k = k.merge(ours, on=["date", "zone"]).dropna()
                gaps = ", ".join(f"{z} {(g['ours'] - g['value']).mean() * 100:+.1f}" for z, g in both_k.groupby("zone"))
                kyos_note = ("Dotted lines: KYOS Capture Rate Index (onshore wind). KYOS uses its own generation "
                             "profile and gives no revenue in negative-price hours, so it is not our definition. "
                             f"Ours minus KYOS, mean over the months shown, points: {gaps}. KYOS snapshot ends "
                             f"{k['date'].max():%Y-%m}. External check only, not used in any gate.")
    if margin and show_se3:
        fig.add_hline(y=0, line_color=ui.zone_colour(data.BENCHMARK), line_width=1.5,
                      annotation_text="SE3 = 0", annotation_position="bottom left",
                      annotation_font=dict(size=11, color=ui.MUTED))
    ui.style_fig(fig, 460, legend=True)
    fig.update_layout(hovermode="x unified", margin=dict(l=4, r=64, t=28, b=8))
    # Hover list sorted by value, largest at the top.
    ui.sorted_hover(fig, hover_series, hover_colours, lambda v: f"{v:.{digits}f}{unit}", hover_dashes)
    if margin:
        fig.update_yaxes(ticksuffix="%")
    st.plotly_chart(fig, key="history_chart", config=ui.CHART_CONFIG)
    shown_low = [(z, t) for z in order if low is not None and z in low for t in low[z].dropna().index]
    if shown_low:
        st.caption("Hollow markers: low coverage. These " + noun + "s have wind data for fewer than 98 % of "
                   "their hours, so Gate 2 and every figure on this page leave them out; the marker is the "
                   "value over the hours that have data: "
                   + ", ".join(f"{z} {t.strftime(date_fmt)} ({cov.loc[t, z]:.1f} % of hours)" for z, t in shown_low)
                   + ".")
    if kyos_note:
        st.caption(kyos_note)
    if res == "Year":
        part = m[m["part_year"]].drop_duplicates("year")
        st.caption("Yearly values are computed over all the hours of the year, not as the mean of the months. "
                   "Reported only: the Gate 2 score uses the months. "
                   + " ".join(f"{r.year} is a part year ({r.first_month} to {r.last_month})." for r in part.itertuples()))

if base_col in NEG_PANEL_FOR:
    with st.expander("Negative and zero prices, share of time", expanded=True, icon=":material/trending_down:"):
        ui.card_header(f"{res} values, {focus}" + (" against SE3" if show_se3 else "") + ", same period.",
                       "Solid: price below zero (P < 0). Dotted: price at or below zero (P ≤ 0); the gap between "
                       "them is time at exactly 0 €/MWh, large in Italy (0 floor) and Spain.")
        fig = go.Figure()
        crisis_band(fig)
        for z in ([data.BENCHMARK] if show_se3 else []) + [focus]:
            fig.add_trace(go.Scatter(x=neg.index, y=neg[z], name=f"{z} · P < 0", mode="lines",
                                     line=dict(color=colors[z], width=2),
                                     hovertemplate=f"{z} P < 0: %{{y:.1f}}%<extra></extra>"))
            fig.add_trace(go.Scatter(x=nonpos.index, y=nonpos[z], name=f"{z} · P ≤ 0", mode="lines",
                                     line=dict(color=colors[z], width=1.4, dash="dot"),
                                     hovertemplate=f"{z} P ≤ 0: %{{y:.1f}}%<extra></extra>"))
        ui.style_fig(fig, 260, legend=True)
        fig.update_layout(hovermode="x unified", margin=dict(l=4, r=12, t=28, b=8))
        neg_zones = ([data.BENCHMARK] if show_se3 else []) + [focus]
        ui.sorted_hover(fig, {**{f"{z} · P < 0": neg[z] for z in neg_zones},
                              **{f"{z} · P ≤ 0": nonpos[z] for z in neg_zones}},
                        {f"{z} · {t}": colors[z] for z in neg_zones for t in ("P < 0", "P ≤ 0")},
                        lambda v: f"{v:.1f}%", {f"{z} · P ≤ 0": "dot" for z in neg_zones})
        fig.update_yaxes(ticksuffix="%")
        st.plotly_chart(fig, key="neg_chart", config=ui.CHART_CONFIG)

# ----------------------------------------------------------------- summary
with ui.card("summary"):
    ui.card_header("Selected period", f"{start:%Y-%m-%d} to {end:%Y-%m-%d}, {res.lower()} values"
                   + (", 2022 excluded" if exclude_2022 else "") + (", 12-month mean" if smooth else ""))
    zones = [focus] + ([data.BENCHMARK] if show_se3 and not margin else []) + others
    rows = []
    for z in zones:
        s = wide[z].dropna()
        r = {"zone": ui.zone_cell(z, colors[z]), "zone_id": z, "mean": ui.num(s.mean(), digits),
             "min": ui.num(s.min(), digits), "max": ui.num(s.max(), digits), "n": len(s)}
        if not margin:
            bb = wide[[z, data.BENCHMARK]].dropna()
            r["ge"] = "—" if z == data.BENCHMARK else ui.pct((bb[z] >= bb[data.BENCHMARK]).mean(), 0)
        rows.append(r)
    cols = [("zone", "Zone", False), ("mean", "Mean", True), ("min", "Min", True), ("max", "Max", True),
            ("n", f"Valid {noun}s", True)]
    if not margin:
        cols.append(("ge", f"{noun.capitalize()}s at or above SE3", True))
    ui.table(rows, cols, row_class=lambda r: "focus" if r["zone_id"] == focus
             else "bench" if r["zone_id"] == data.BENCHMARK else "")
    with st.expander(f"{res}ly data".replace("Dayly", "Daily")):
        out = wide[[z for z in [focus] + ([data.BENCHMARK] if show_se3 else []) + others if z in wide]].reset_index()
        out["date"] = out["date"].dt.strftime({"Month": "%Y-%m", "Year": "%Y"}.get(res, "%Y-%m-%d"))
        st.dataframe(out, hide_index=True, width="stretch")
        st.download_button("Download CSV", out.to_csv(index=False), file_name=f"{col}_{table_kind}.csv",
                           mime="text/csv", icon=":material/download:")

ui.note(f"Source: {data.source_name(table_kind)}"
        + (f", {data.KYOS_SOURCE}" if show_kyos and col in KYOS_INDICATORS and res == "Month" else "") + ".")
