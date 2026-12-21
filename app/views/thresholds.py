"""Page · The rule table every verdict reads (ported from dashboard/app.py, Thresholds tab)."""

from core import data, ui

ui.page_header(
    "Method & data / Thresholds",
    "Thresholds",
    "Every rule value behind the Gate 2 and Gate 4 verdicts, from config/thresholds_pw04.csv.",
)

thr = data.thresholds()
ui.callout("How a change works",
           "The metrics scripts read every rule value from this one table and write the verdicts to files; this app "
           "reads those files. A change here shows up after the metrics scripts are run again "
           "(<code>python -m metrics.gate2_monthly</code>, <code>python -m metrics.futures_liquidity</code>). "
           "One exception: the app reads <code>se3_reference</code> directly, because the verdict file already holds "
           "every reference. "
           "<b>decided</b> = settled. "
           "<b>working</b> = a working value, not yet decided by Methodology & Validation; it stays adjustable "
           "until the 11 December Flower visit.")

for gate, title in (("gate2", "Gate 2 · monthly comparison with SE3"), ("gate4", "Gate 4 · futures liquidity")):
    g = thr[thr["gate"] == gate]
    with ui.card(f"thr_{gate}"):
        ui.card_header(title, f"{len(g)} values")
        ui.table([{"s": f"<code>{ui.esc(r.setting)}</code>", "v": ui.esc(r.value), "u": ui.esc(r.unit),
                   "m": ui.esc(r.meaning), "st": ui.esc(r.status), "by": ui.esc(r.set_by), "src": ui.esc(r.source)}
                  for r in g.itertuples()],
                 [("s", "Setting", False), ("v", "Value", True), ("u", "Unit", False), ("m", "Meaning", False),
                  ("st", "Status", False), ("by", "Set by", False), ("src", "Source", False)])

ui.note("Source: config/thresholds_pw04.csv.")
