"""Whether some customers respond differently, and how far to trust it."""
import streamlit as st

from ui import components as ui
from ui.data import SEGMENTS, c, require_results, segment_rows
from ui.format import money, p_value, points, signed, span

r = require_results()
ui.page_title("Customer insights", "Past purchases change who visits. No customer group was shown to respond differently in spend.")
with st.container(horizontal=True, gap="medium", key="filters"):
    segment = {"Past purchases": "affinity", "New or established": "customer_type"}[
        st.radio("Group customers by", ["Past purchases", "New or established"], key="pick_segment", horizontal=True, width="content")]
    visits = st.radio("Outcome", ["Visits", "Spend"], key="pick_outcome", horizontal=True, width="content") == "Visits"
    email = st.radio("Email", ["Both", "Men's", "Women's"], key="pick_email", horizontal=True, width="content")
    held_out = st.radio("Customers used", ["Confirmation half", "Exploration half"], key="pick_half", horizontal=True, width="content") == "Confirmation half"

arms = {"Both": c.EMAILS, "Men's": ["mens"], "Women's": ["womens"]}[email]
rows = [dict(label=x["label"], sub=f"{c.ARMS[x['arm']]}, {x['n']:,} customers", value=x["value"], lo=x["lo"], hi=x["hi"], color=x["arm"], key=True,
             divider=x["first"] and i > 0, detail=f"{x['n']:,} emailed, {x['n_control']:,} not emailed")
        for i, x in enumerate(segment_rows(segment, "visit" if visits else "spend", arms, held_out))]
domain, ticks = ((-.02, .2), [0, .05, .1, .15, .2]) if visits else ((-1, 3), [-1, 0, 1, 2, 3])
with st.container(key="panel_segments"):
    ui.heading("Effect of each email within each group",
               "Held-out customers, not used to choose what to look for. Intervals describe each group alone and are not adjusted. The formal tests are in the next table."
               if held_out else "Used to find ideas, so treat these as leads and not results. The published results have no intervals for this half.",
               tag="Held-out data" if held_out else "Exploratory data")
    ui.interval_plot(rows, domain, ticks, points if visits else money, "Extra visits, percentage points" if visits else "Extra spend per customer", label_width=220)

ui.section_gap()
ui.heading("Three differences chosen on one half, then tested on the other", "Each row compares two customer groups. A difference in visits only matters commercially if spend follows.")
ui.table([("Comparison", ""), ("Customers", ""), ("Gap in visits", ""), ("p, Holm-adjusted", ""), ("Visits", "l"), ("Gap in spend", ""), ("95% interval", ""), ("Spend", "l")],
         [[f'<div class="wrap">{x["label"]}</div>', f"{x['n']:,}", f'<span class="big">{signed(points(x["diff"]))}</span>', p_value(x["p_holm"]),
           ui.evidence("yes", "Established") if x["p_holm"] < c.ALPHA else ui.evidence("no", "Not shown"), signed(money(x["spend_diff"])),
           f'<span class="mut">{span(x["spend_lo"], x["spend_hi"], money)}</span>',
           ui.evidence("no", "Not shown") if x["spend_lo"] <= 0 <= x["spend_hi"] else ui.evidence("yes", "Established")] for x in r["confirm"]])

ui.section_gap()
with st.container(key="panel_open"):
    ui.heading("The open question: which email suits women's-only buyers?",
               "Men's email minus women's email, spend per customer. The two halves point in opposite directions, and every interval includes zero.")
    h = r["creative_by_half"]
    ui.interval_plot([dict(label=t, value=h[k]["diff"], lo=h[k]["lo"], hi=h[k]["hi"], color="ink2")
                      for t, k in (("Exploration half", "A"), ("Confirmation half", "B"), ("All women's-only buyers", "All"))],
                     (-1, 1), [-1, -.5, 0, .5, 1], money, "←&ensp;women's email better&emsp;&emsp;&emsp;men's email better&ensp;→")
