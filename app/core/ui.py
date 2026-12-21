"""Shared UI system: a bright, card-based product dashboard.

Colour has fixed jobs, used the same way on every page:
- Zones: every zone has one colour from its national flag or national colour (ZONE_COLOURS), the
  same on every chart, map marker and table dot. SE3, the benchmark, is Swedish blue.
- PRIMARY (blue): interface accents only (links, selected controls), not data.
- Status colours (green, amber, red, grey) belong to gate verdicts only, always with a word.
"""

from __future__ import annotations

import html
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PRIMARY = "#257DE0"

# Each zone keeps one colour taken from its national flag or national colour, on every
# chart (colour follows the zone, never its rank). Yellows are darkened so they read on white.
# Italy's seven zones share the Italian green family; each also has a fixed dash, so two Italian
# zones on one chart stay apart without relying on colour alone.
ZONE_COLOURS = {
    "SE3": "#006AA7",       # Sweden: flag blue
    "NL": "#F36C21",        # Netherlands: orange, the national colour
    "DE-LU": "#1F1F1F",     # Germany: flag black
    "ES": "#AA151B",        # Spain: flag red
    "PL": "#E8475F",        # Poland: flag crimson, lightened to separate it from Spain
    "LT": "#D9A400",        # Lithuania: flag yellow, darkened
    "IT-SUD": "#009246",    # Italy: flag green (also the national reference zone today)
    "IT-NORD": "#00502A",
    "IT-CNOR": "#7CC48F",
    "IT-CSUD": "#3F8F3A",
    "IT-CALA": "#0E8C7F",
    "IT-SICI": "#8A9A1B",
    "IT-SARD": "#4FA3A0",
}
# Dotted lines are kept for the KYOS index and P <= 0, so no zone uses "dot".
ZONE_DASH = {"IT-NORD": "dash", "IT-CNOR": "longdash", "IT-CSUD": "dashdot", "IT-CALA": "longdashdot",
             "IT-SICI": "10px,3px,2px,3px", "IT-SARD": "12px,4px"}


def zone_colour(zone: str) -> str:
    return ZONE_COLOURS.get(zone, MUTED)


# Futures areas (EEX) map onto zones: DE -> DE-LU, IT -> Italy's flag green. NORDIC is the system price.
AREA_ZONE = {"DE": "DE-LU", "IT": "IT-SUD"}


def area_colour(area: str) -> str:
    return FAINT if area == "NORDIC" else zone_colour(AREA_ZONE.get(area, area))


def zone_dash(zone: str) -> str:
    return ZONE_DASH.get(zone, "solid")
INK = "#111827"
MUTED = "#6B7280"
FAINT = "#9CA3AF"
BORDER = "#E3E7EE"
GRID = "#EEF1F5"
BG = "#F6F7FB"
SANS = '"Source Sans", -apple-system, "Segoe UI", sans-serif'

STATUS = {   # verdict -> (label, text colour, background)
    "PASS": ("Pass", "#0F7B3A", "#E6F6EC"),
    "CONDITIONAL": ("Conditional", "#8A5A00", "#FFF3D6"),
    "FAIL": ("Fail", "#B42318", "#FDECEC"),
    "ND": ("Not determined", "#4B5563", "#EEF0F3"),
}
SCORE_STATUS = {"2": "PASS", "1": "CONDITIONAL", "0": "FAIL"}

# Paths of the page files, relative to the main script (for st.page_link).
PAGE_PORTFOLIO = "views/portfolio.py"
PAGE_COUNTRY = "views/country.py"
PAGE_HISTORY = "views/history.py"
PAGE_SOURCES = "views/sources.py"
PAGE_VERDICTS = "views/verdicts.py"
PAGE_LIQUIDITY = "views/liquidity.py"
PAGE_THRESHOLDS = "views/thresholds.py"
PAGE_CHECKLISTS = "views/checklists.py"

CSS = f"""
<style>
.block-container {{ max-width: 1420px; padding-top: 1.6rem; padding-bottom: 3rem; }}
h1 {{ font-size: 1.65rem !important; letter-spacing: -0.015em; padding-bottom: 0.1rem !important; }}
h2 {{ font-size: 1.2rem !important; }}
h3 {{ font-size: 1.02rem !important; }}

/* Cards: any container created with a key starting with "card", "kpi" or "filters". */
[class*="st-key-card"], [class*="st-key-kpi"], [class*="st-key-filters"] {{ background: #FFFFFF;
    border: 1px solid {BORDER}; border-radius: 12px; box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04); }}
[class*="st-key-card"] {{ padding: 1.05rem 1.2rem 1.0rem 1.2rem; }}
[class*="st-key-kpi"] {{ padding: 0.9rem 1.1rem 0.7rem 1.1rem; }}
[class*="st-key-filters"] {{ padding: 0.8rem 1.1rem 0.5rem 1.1rem; box-shadow: none; }}

/* Long page titles (e.g. "... (Under development)") wrap instead of being cut off. */
[data-testid="stSidebarNavLink"] span, [data-testid="stSidebarNavLink"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebarNavLink"] p {{ white-space: normal !important; overflow: visible !important;
    text-overflow: clip !important; height: auto !important; line-height: 1.3; }}
[data-testid="stSidebarNavLink"] {{ height: auto !important; min-height: 2rem; padding-top: 0.3rem;
    padding-bottom: 0.3rem; }}
[data-testid="stMetricLabel"] p {{ font-size: 0.82rem !important; color: {MUTED} !important; font-weight: 500; }}
[data-testid="stMetricValue"] {{ font-size: 1.75rem !important; font-weight: 700; color: {INK};
    font-variant-numeric: tabular-nums; }}
[data-testid="stExpander"] details {{ background: #FFFFFF; border-radius: 10px; }}

.crumb {{ font-size: 0.8rem; color: {MUTED}; margin: 0 0 0.15rem 0; }}
.sub {{ font-size: 0.95rem; color: {MUTED}; margin: 0 0 0.2rem 0; max-width: 60rem; }}
.card-title {{ font-size: 1.0rem; font-weight: 650; color: {INK}; margin: 0; }}
.card-sub {{ font-size: 0.83rem; color: {MUTED}; margin: 0.1rem 0 0.5rem 0; }}
.note {{ font-size: 0.8rem; color: {MUTED}; line-height: 1.45; margin: 0.3rem 0 0 0; }}

.callout {{ display: flex; gap: 0.8rem; align-items: flex-start; background: #FFF8EB; border: 1px solid #F3D9A4;
    border-radius: 12px; padding: 0.85rem 1.1rem; margin: 0.4rem 0 0.2rem 0; }}
.callout .tag {{ flex: none; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase;
    color: #8A5A00; background: #FFEBC2; border-radius: 6px; padding: 0.15rem 0.5rem; }}
.callout p {{ margin: 0; font-size: 0.9rem; color: #3D3420; line-height: 1.5; }}
.callout b {{ color: {INK}; }}

.badge {{ display: inline-block; font-size: 0.76rem; font-weight: 600; border-radius: 999px;
    padding: 0.12rem 0.6rem; white-space: nowrap; line-height: 1.4; }}
.dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 0.45rem;
    vertical-align: 1px; }}
.flag {{ color: #8A5A00; font-weight: 700; }}

/* Data-notes popover: term / text rows. */
.dn-row {{ display: grid; grid-template-columns: 9.5rem 1fr; gap: 0.8rem; padding: 0.45rem 0;
    border-bottom: 1px solid {GRID}; font-size: 0.86rem; line-height: 1.4; max-width: 34rem; }}
.dn-row:last-child {{ border-bottom: none; }}
.dn-term {{ color: {MUTED}; font-weight: 600; }}
.dn-text {{ color: {INK}; }}

/* Gate status rows (in-page links) and gate detail headings on the country page. */
.gate-list {{ display: flex; flex-direction: column; gap: 0.35rem; margin-bottom: 0.4rem; }}
.gate-list a {{ display: flex; justify-content: space-between; align-items: center; gap: 0.6rem;
    padding: 0.42rem 0.75rem; border: 1px solid {BORDER}; border-radius: 8px; color: {INK} !important;
    text-decoration: none !important; font-size: 0.9rem; }}
.gate-list a:hover {{ border-color: {PRIMARY}; background: #F5F9FF; }}
.gate-head {{ display: flex; justify-content: space-between; align-items: center; gap: 0.6rem;
    margin: 0.9rem 0 0.3rem 0; padding-top: 0.6rem; border-top: 1px solid {BORDER}; font-size: 1rem;
    scroll-margin-top: 4.5rem; }}
.gate-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.6rem; margin-bottom: 0.3rem; }}
.gate-grid div {{ border: 1px solid {BORDER}; border-radius: 10px; padding: 0.6rem 0.75rem; background: #FFFFFF; }}
.gate-grid .lbl {{ display: block; font-size: 0.78rem; color: {MUTED}; margin-bottom: 0.3rem; }}

.stMarkdown table.dt, .stMarkdown table.dt th, .stMarkdown table.dt td {{ border-left: none !important;
    border-right: none !important; border-top: none !important; }}
table.dt {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; margin: 0.2rem 0; }}
table.dt th {{ text-align: left; font-weight: 600; font-size: 0.75rem; color: {MUTED}; background: #F8FAFC !important;
    border-bottom: 1px solid {BORDER} !important; padding: 0.5rem 0.5rem; white-space: nowrap; }}
table.dt td {{ border-bottom: 1px solid {GRID} !important; padding: 0.5rem 0.5rem; color: {INK};
    background: #FFFFFF !important; vertical-align: middle; }}
table.dt tr:hover td {{ background: #F8FAFC !important; }}
table.dt td.n, table.dt th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.dt tr.bench td {{ background: #F2F7FC !important; }}
table.dt tr.focus td {{ font-weight: 600; }}
table.dt .muted {{ color: {MUTED}; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ layout

def esc(x) -> str:
    return html.escape(str(x))


def note(text: str) -> None:
    st.markdown(f'<p class="note">{text}</p>', unsafe_allow_html=True)


def page_header(crumb: str, title: str, sub: str) -> None:
    st.markdown(f'<p class="crumb">{esc(crumb)}</p>', unsafe_allow_html=True)
    st.title(title, anchor=False)
    st.markdown(f'<p class="sub">{sub}</p>', unsafe_allow_html=True)


def card(key: str, **kw):
    """A white card. Use as a context manager: `with ui.card("x"):`."""
    return st.container(key=f"card_{key}", **kw)


def card_header(title: str, sub: str | None = None, notes: list[tuple[str, str]] | None = None,
                key: str | None = None) -> None:
    """Card title, optional subtitle, and an optional "Data notes" popover at the right (see data_notes)."""
    head = f'<p class="card-title">{title}</p>' + (f'<p class="card-sub">{sub}</p>' if sub else
                                                    '<div style="height:0.5rem"></div>')
    if not notes:
        st.markdown(head, unsafe_allow_html=True)
        return
    left, right = st.columns([5, 1], vertical_alignment="center")
    left.markdown(head, unsafe_allow_html=True)
    with right:
        data_notes(notes, key=key or title)


def data_notes(notes: list[tuple[str, str]], key: str, label: str = "Data notes") -> None:
    """Explanations of a section (source, date range, caveats), hidden behind a small popover button
    instead of long sentences on the page. `notes` = [(term, short text)], text may hold Markdown."""
    with st.container(horizontal_alignment="right"):
        with st.popover(label, icon=":material/info:", type="tertiary", key=f"notes_{key}"):
            st.markdown("".join(f'<div class="dn-row"><span class="dn-term">{esc(t)}</span>'
                                f'<span class="dn-text">{d}</span></div>' for t, d in notes),
                        unsafe_allow_html=True)


def kpi(key: str, label: str, value: str, delta: str | None = None, delta_color: str = "normal",
        help: str | None = None, chart: list | None = None, delta_description: str | None = None,
        height: int | str = "content") -> None:
    """KPI tile. Informational deltas (delta_color="off") get no arrow. Give every tile in a row
    the same `height` when some of them carry a sparkline."""
    with st.container(key=f"kpi_{key}"):
        st.metric(label, value, delta, delta_color=delta_color, help=help, chart_data=chart,
                  chart_type="area", delta_description=delta_description, height=height,
                  delta_arrow="off" if delta_color == "off" else "auto")


def callout(tag: str, body: str) -> None:
    st.markdown(f'<div class="callout"><span class="tag">{esc(tag)}</span><p>{body}</p></div>',
                unsafe_allow_html=True)


# ---------------------------------------------------------------- verdicts

def verdict_word(v: str | None) -> str:
    return STATUS.get((v or "ND").upper(), STATUS["ND"])[0]


def role_tag(text: str) -> str:
    """A neutral label for a role (e.g. national reference zone). Not a verdict, so no status colour."""
    return (f'<span class="badge" style="color:{PRIMARY};background:#E8F1FC;border:1px solid #C9DDF6">'
            f'{esc(text)}</span>')


def badge(v: str | None, text: str | None = None) -> str:
    label, fg, bg = STATUS.get((v or "ND").upper(), STATUS["ND"])
    return f'<span class="badge" style="color:{fg};background:{bg}">{esc(text or label)}</span>'


def score_word(s: str) -> str:
    return "n.d." if s == "ND" else str(s)


def score_badge(s: str) -> str:
    return badge(SCORE_STATUS.get(str(s), "ND"), f"Score {score_word(s)}")


def check_evidence(c, long_version: str) -> None:
    """One Market Research check: the current evidence line, its status, and the older long text under its date."""
    st.markdown(c.evidence)
    bits = [f"Evidence: {c.status.lower()}", c.evidence_type.lower()]
    if c.previous_score:
        bits.append(f"score before: {c.previous_score}")
    if c.ruling:
        bits.append(f"Methodology note: {c.ruling}")
    note(esc(" · ".join(bits)))
    if c.evidence_long:
        note(f"<b>Longer text from {esc(long_version)}.</b> If it differs from the line above, the line above is newer.")
        st.markdown(c.evidence_long)


def zone_cell(zone: str, color: str | None = None) -> str:
    c = color or zone_colour(zone)
    return f'<span style="white-space:nowrap"><span class="dot" style="background:{c}"></span>{esc(zone)}</span>'


# ---------------------------------------------------------------- numbers

def is_missing(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or (x is pd.NA)


def pct(x, digits: int = 1, signed: bool = False) -> str:
    if is_missing(x):
        return "n/a"
    return f"{x * 100:+.{digits}f}%" if signed else f"{x * 100:.{digits}f}%"


def num(x, digits: int = 1, unit: str = "") -> str:
    if is_missing(x):
        return "n/a"
    return f"{x:,.{digits}f}{(' ' + unit) if unit else ''}"


# ----------------------------------------------------------------- tables

def table(rows: list[dict], cols: list[tuple[str, str, bool]], row_class=None) -> None:
    """Data table. cols = [(key, header, numeric)]. row_class(row) -> '', 'bench' or 'focus'."""
    head = "".join(f'<th class="{"n" if n else ""}">{h}</th>' for _, h, n in cols)
    body = []
    for r in rows:
        cls = row_class(r) if row_class else ""
        tds = "".join(f'<td class="{"n" if n else ""}">{r.get(k, "")}</td>' for k, _, n in cols)
        body.append(f'<tr class="{cls}">{tds}</tr>')
    st.markdown(f'<div style="overflow-x:auto"><table class="dt"><thead><tr>{head}</tr></thead>'
                f'<tbody>{"".join(body)}</tbody></table></div>', unsafe_allow_html=True)


# ----------------------------------------------------------------- charts

CHART_CONFIG = {"displayModeBar": False}


def style_fig(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height, template="none", paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family=SANS, size=12, color=INK), margin=dict(l=4, r=12, t=8, b=8),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, font=dict(size=12),
                    bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="white", bordercolor=BORDER, font=dict(family=SANS, color=INK, size=12)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=BORDER, tickfont=dict(color=MUTED), ticks="")
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)",
                     tickfont=dict(color=MUTED))
    return fig


LINE_GLYPH = {"solid": "━━", "dash": "╍╍", "dot": "┅┅"}   # hover key: a short line in the trace's style


def sorted_hover(fig: go.Figure, series: dict[str, pd.Series], colours: dict[str, str], fmt,
                 dashes: dict[str, str] | None = None) -> go.Figure:
    """Unified hover listing the values at the cursor, largest at the top.

    Plotly orders a unified hover by trace, not by value, so the visible traces get no hover of their
    own and one invisible trace carries a pre-sorted list per x position. `series` maps a label to its
    values (indexed by x); `colours` maps the same labels to their line colours; `fmt(v)` formats one
    value; `dashes` maps a label to "solid", "dash" or "dot" so the key matches its line. Call after all
    visible traces are added.
    """
    df = pd.DataFrame(series)
    if df.empty:
        return fig
    fig.update_traces(hoverinfo="skip", hovertemplate=None)
    lines = []
    for _, row in df.iterrows():
        vals = row.dropna().sort_values(ascending=False)
        lines.append("<br>".join(
            f'<span style="color:{colours.get(k, MUTED)}">{LINE_GLYPH[(dashes or {}).get(k, "solid")]}</span>'
            f' {esc(k)}: {fmt(v)}' for k, v in vals.items()))
    anchor = df.mean(axis=1)            # inside the plotted range, so the axis does not move
    fig.add_trace(go.Scatter(x=df.index, y=anchor, mode="lines", line=dict(width=0, color="rgba(0,0,0,0)"),
                             customdata=lines, hovertemplate="%{customdata}<extra></extra>",
                             showlegend=False, connectgaps=True))
    fig.update_layout(hovermode="x unified")
    return fig
