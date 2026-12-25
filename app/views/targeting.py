"""Compare sending policies under the visitor's own margin and cost."""
from math import isclose

import pandas as pd
import streamlit as st

from ui import charts, components as ui
from ui.data import EVERYONE, HELD_OUT, c, profit_interval, require_results, scenario
from ui.format import money, money0, span
from ui.theme import POLICY_TOKEN

r = require_results()
ui.page_title("Targeting strategy", "Compare sending to everyone, sending to some, and sending nothing. Targeting was not shown to beat the simple policy, and this test was too small to rule out a modest gain.")
st.session_state.setdefault("pick_margin", int(c.BASE_MARGIN * 100))
st.session_state.setdefault("pick_cost", c.BASE_COST)
with st.container(key="panel_assumptions"):
    one, two, three = st.columns(3, gap="medium")
    margin = one.slider("Margin on spend (your assumption)", 5, 80, step=5, format="%d%%", key="pick_margin") / 100
    cost = two.slider("Full cost per send (your assumption)", 0.0, 1.0, step=0.01, format="$%.2f", key="pick_cost",
                      help="Include creative work and the value of people who unsubscribe, not only the delivery fee.")
    sample = three.radio("Customers used", [HELD_OUT, EVERYONE], key="pick_sample", horizontal=True)
    st.html('<p class="txt mut sm">Spending is what the experiment observed; profit is a scenario built on your two assumptions. The held-out half is the '
            "fair test for the targeted policies, because they were fixed before it was opened.</p>")

t = scenario(sample, margin, cost)
best = t.loc[t.profit.idxmax()]
if best.policy == "no_email":
    message = "At these assumptions, every email policy is estimated to lose money"
elif best.lo <= 0:
    message = f"{best.label} has the highest estimate, but its interval includes a loss"
elif best.policy == "mens_all":
    message = f"{best.label} has the highest estimate, and its whole interval is above zero"
elif best.vs_lo > 0:
    message = f"{best.label} has the highest estimate, ahead of the men's email to everyone"
else:
    message = f"{best.label} has the highest estimate, but a lead over the men's email to everyone is not shown"

ui.section_gap()
base = isclose(margin, c.BASE_MARGIN) and isclose(cost, c.BASE_COST)
ui.heading(message, f"Profit per 1,000 customers compared with sending nothing, at a {margin:.0%} margin and {money(cost)} per send. {sample}.",
           tag="Published assumptions" if base else "Your scenario")
domain, ticks = ui.nice_scale([*t.lo, *t.hi])
ui.interval_plot([dict(label=x.label, sub=f"{x.share_emailed:.0%} emailed", value=x.profit, lo=x.lo, hi=x.hi, color=POLICY_TOKEN[x.policy],
                       detail=f"Observed extra spend: {money0(x.incremental_spend)} per 1,000") for x in t.itertuples()],
                 domain, ticks, money0, "Profit per 1,000 customers", label_width=250)

ui.section_gap()
left, right = st.columns(2, gap="large")
with left:
    ui.heading("Does any policy beat one email for everyone?", "Profit per 1,000 customers, compared with the men's email to everyone")
    ui.table([("Policy", ""), ("Lead", ""), ("95% interval", ""), ("Advantage", "l")],
             [[f'<div class="wrap">{x.label}</div>', f'<span class="big">{money0(x.vs_reference)}</span>', f'<span class="mut">{span(x.vs_lo, x.vs_hi, money0)}</span>',
               ui.evidence("yes", "Shown") if x.vs_lo > 0 else ui.evidence("no", "Worse" if x.vs_hi < 0 else "Not shown")]
              for x in t.itertuples() if x.policy != "mens_all"])
    held, full = r["lead_power"]["held_out"], r["lead_power"]["all"]
    ui.note(f"<b>Not shown does not mean no gain.</b> At a {c.BASE_MARGIN:.0%} margin, the held-out half could reliably detect a lead for the matched policy "
            f"of about {money0(held['detectable'])}, and all customers about {money0(full['detectable'])}. If the true lead were {money0(held['lead'])}, "
            f"the held-out half would find it only {held['power_at_held_out_lead']:.0%} of the time.")
    ui.note("<b>The planned targeting rule chose the men's email for every group.</b> It is therefore the same as emailing everyone and could not beat it. "
            "The two targeted policies here were added to the plan afterwards, before the held-out half was opened.")
with right:
    ui.heading("When does the men's email to everyone pay?", f"By margin and cost per send. {sample}.")

    def cell(m, k):
        v, lo, hi = profit_interval(sample, "mens_all", m, k)
        level, word = ("yes", "pays") if lo > 0 else ("no", "loses money") if hi < 0 else ("half", "could go either way")
        here = ' class="on"' if isclose(m, margin) and isclose(k, cost) else ""
        return f'<div{here} title="{money0(v)} per 1,000 ({span(lo, hi, money0)}): {word}">{ui.evidence(level, "")}</div>'

    ui.table([("Margin", "")] + [(money(k), "") for k in c.COST_GRID], [[f"{m:.0%}"] + [cell(m, k) for k in c.COST_GRID] for m in c.MARGIN_GRID], css="mx")
    st.html(f'<div class="lg">{ui.evidence("yes", "Pays")}{ui.evidence("half", "Could go either way")}{ui.evidence("no", "Loses money")}</div>')

ui.section_gap()
ui.heading("How profit falls as sending gets more expensive", "The shaded band is the 95% interval for the highlighted policy. The dashed line marks the cost you chose.")
short = {"Men's to everyone": "mens_all", "Women's to everyone": "womens_all", "Skip men's-only": "selective", "Matched": "matched"}
selected = short[st.radio("Highlight", list(short), key="pick_policy", horizontal=True)]
rows = [(x, k / 20, *profit_interval(sample, x.policy, margin, k / 20)) for x in t.itertuples() if x.policy != "no_email" for k in range(21)]
lines = pd.DataFrame([dict(policy=x.policy, label=x.label, cost=k, profit=v, lo=lo, hi=hi, interval=span(lo, hi, money0)) for x, k, v, lo, hi in rows])
st.altair_chart(charts.profit_by_cost(lines, selected, cost), theme=None, width="stretch")
