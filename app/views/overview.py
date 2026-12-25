"""What was tested, what was learned, and what to do about it."""
import streamlit as st

from ui import components as ui
from ui.data import BREAK_EVEN_SPEND, HELD_OUT, c, effect, published_policies, require_results
from ui.format import money, money0, percent

r = require_results()
mens, womens = effect("spend", "mens"), effect("spend", "womens")
matched = published_policies(HELD_OUT)["matched"]
gap = max(abs(b[k]) for b in r["balance"] for k in ("mens_smd", "womens_smd"))
buyers = {x["arm"]: x["buyers"] for x in r["validity"]["spend_distribution"]}

main, side = st.columns([2.1, 1], gap="large")
with main:
    st.html(f'<h1 class="t1">Send the men\'s email to everyone, if a send costs less than about {money(r["cost_ceiling"]["mens_all"])}</h1>'
            f'<p class="lede">It added {money(mens["diff"])} of spend per customer over two weeks. Choosing the email by past purchases was '
            'not shown to earn more, but this test was too small to rule out a useful gain.</p>'
            f'<p class="txt mut sm" style="margin-top:14px">The cost limit assumes the business keeps {c.BASE_MARGIN:.0%} of each dollar spent. '
            "That margin is an assumption, not something the experiment measured.</p>")
    with st.container(key="panel_effect"):
        ui.heading("Both emails raised spend, but only the men's clearly pays for itself",
                   f"Extra spend per customer against no email, all {r['n']:,} customers. At a {money(c.BASE_COST)} send cost and "
                   f"{c.BASE_MARGIN:.0%} margin, an email must add {money(BREAK_EVEN_SPEND)} to break even.")
        ui.interval_plot(
            [dict(label=c.ARMS[a], value=e["diff"], lo=e["lo"], hi=e["hi"], color=a, key=True,
                  detail=f"{e['n_treat']:,} emailed, {e['n_control']:,} not emailed") for a, e in (("mens", mens), ("womens", womens))],
            (0, 1.2), [0, .2, .4, .6, .8, 1, 1.2], money, "Extra spend per customer", label_width=128,
            reference=(BREAK_EVEN_SPEND, f"Break-even {money(BREAK_EVEN_SPEND)}"))
with side, st.container(key="panel_trust"):
    ui.heading("Can the result be trusted?", "Two checks on the random split, and one caution")
    ui.findings([
        (ui.evidence("yes", "Pass"), "", f"Group sizes fit an equal three-way split (p&nbsp;=&nbsp;{r['srm']['p']:.2f})"),
        (ui.evidence("yes", "Pass"), "", f"Largest gap in any customer trait is {gap:.3f} standard deviations"),
        (ui.evidence("half", "Caution"), "", "On the held-out half alone, the recommendation is not conclusive"),
    ], width="76px")

ui.section_gap()
st.html('<h2 class="t2">What was tested</h2><p class="txt mut">Does a merchandise email make past customers spend more, and should everyone get the same one?</p>')
ui.facts([("Design", "Random three-way split"), ("Customers", f"{r['n']:,}, all bought in the past year"),
          ("Measured for", "Two weeks after one send"), ("Primary metric", "Spend per customer"),
          ("Correction", ui.tip("Holm, across six tests", "Testing six things raises the chance of a false alarm. Holm's method makes each p-value stricter to allow for that."))])
arms = {x["arm"]: x for x in r["arms"]}
ui.table([("Group", ""), ("Customers", ""), ("Visited the site", ""), ("Bought", ""), ("Buyers", ""), ("Spend per customer", ""), ("Spend per buyer", "")],
         [[ui.key(a) + c.ARMS[a], f"{x['customers']:,}", percent(x["visit_rate"]), percent(x["conversion_rate"], 2), f"{buyers[a]:,}",
           f'<span class="big">{money(x["spend_per_customer"])}</span>', money(x["spend_per_buyer"])]
          for a, x in ((a, arms[a]) for a in ("mens", "womens", "none"))])

ui.section_gap()
left, right = st.columns(2, gap="large")
mw = r["mens_vs_womens"]
with left:
    ui.findings([
        (ui.evidence("yes", "Established"), "Both emails raise visits, buyers and spend", "All six results hold after correction for testing six things."),
        (ui.evidence("half", "Suggestive"), "The men's email looks stronger",
         f"{money(mw['diff'])} more per customer than the women's, but the interval ({money(mw['lo'])} to {money(mw['hi'])}) only just clears zero."),
        (ui.evidence("yes", "Visits only"), "Past purchases change who visits", "No matching difference in spend was shown."),
        (ui.evidence("no", "Not shown"), "Targeting beats one email for everyone",
         f"On held-out customers its lead was {money0(matched['vs_reference'])} per 1,000 customers, with an interval from "
         f"{money0(matched['vs_lo'])} to {money0(matched['vs_hi'])}. That half could reliably detect only a lead of about "
         f"{money0(r['lead_power']['held_out']['detectable'])}, so a smaller gain remains possible."),
    ], title="What was learned")
with right:
    ui.findings([
        ("", "Long-term effects", "Unsubscribes, repeat sends and later purchases were not recorded."),
        ("", "Today's effect size", "The data is from 2008. Reuse the method and measure the effect again."),
        ("", "The effect of reading the email", "Opens were not recorded, so results are per customer assigned an email."),
    ], title="What this can't tell you")
