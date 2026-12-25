"""The recommendation, what supports it, and what to test next."""
from math import ceil

import pandas as pd
import streamlit as st

from nudge.power import n_per_arm_means, n_per_arm_rates
from ui import charts, components as ui
from ui.data import EVERYONE, HELD_OUT, c, effect, published_policies, require_results
from ui.format import money, money0, percent, points, span

r = require_results()
held, everyone = published_policies(HELD_OUT), published_policies(EVERYONE)
ceiling, even = r["cost_ceiling"]["mens_all"], r["break_even"]["mens_all"]
ui.page_title("Decision workspace", "The recommendation, what supports it, and what to test before going further.")
st.html(f'<div class="decide"><div><p class="mut sm" style="margin:0 0 4px">Recommended action</p><h2 class="t1 s">Send the men\'s email to everyone. Don\'t build targeting yet.</h2>'
        f'<p class="txt mut">Go ahead only if the full cost of a send, including creative work and unsubscribes, is under about {money(ceiling)}. '
        f'Check the {c.BASE_MARGIN:.0%} margin with finance first.</p></div><div class="pair">'
        f'<div><div class="num">{money(ceiling)}</div><p class="txt mut sm">Cost per send up to which the whole 95% interval is profitable</p></div>'
        f'<div><div class="num">{money(even)}</div><p class="txt mut sm">Cost per send at which the best estimate only breaks even</p></div></div></div>')

ui.section_gap()
left, right = st.columns(2, gap="large")
with left:
    ui.findings([
        (ui.evidence("yes", "Established"), "Emails caused extra spending",
         f"{money(effect('spend', 'mens')['diff'])} per customer for the men's, {money(effect('spend', 'womens')['diff'])} for the women's."),
        (ui.evidence("yes", "Established"), "Past purchases shape visits",
         f"The women's email raised visits {points(r['confirm'][0]['diff'])} more among women's-only buyers than men's-only buyers."),
    ], title="What the experiment established")
with right:
    ui.findings([
        (ui.evidence("half", "Unsettled"), "Profit of the simple policy", "The held-out half alone does not rule out a small loss."),
        (ui.evidence("no", "Not shown"), "Any gain from targeting",
         "The interval for its lead includes zero on both sets of customers, and neither set was large enough to rule out a modest gain. "
         "The targeting rule set out in the plan chose the men's email for every group, so it matched the simple policy."),
    ], title="What remains uncertain")

ui.section_gap()
ui.heading("How the rule written before the analysis turned out", f"At a {c.BASE_MARGIN:.0%} margin and {money(c.BASE_COST)} per send. Profit per 1,000 customers, 95% intervals.")


def rule(label, policy, lo, hi):
    row = [f'<div class="wrap">{label}</div>']
    for p in (held[policy], everyone[policy]):
        row += [span(p[lo], p[hi], money0), ui.evidence("yes", "Yes") if p[lo] > 0 else ui.evidence("no", "No")]
    return row


ui.table([("Condition", ""), (HELD_OUT, ""), ("Met?", "l"), (EVERYONE, ""), ("Met?", "l")],
         [rule("Men's email to everyone beats sending nothing", "mens_all", "lo", "hi"), rule("Matched email beats sending nothing", "matched", "lo", "hi"),
          rule("Matched email beats the men's email to everyone", "matched", "vs_lo", "vs_hi")])
ui.note("<b>This was a judgement call.</b> The recommendation uses all customers, because emailing everyone was not designed on any part of the data. "
        "That choice was made after seeing both results. A stricter reader could ask for the follow-up test first.")

ui.section_gap()
WHO = {"Women's-only buyers": "womens_only", "Men's-only buyers": "mens_only", "Buyers of both lines": "both", "All customers": "all"}
ARM = {v: k for k, v in c.ARMS.items()}
test = r["next_test"]
with st.container(key="panel_next"):
    ui.heading("Plan the next test", "Uses the averages and spread measured in this experiment. It opens on the unanswered question: "
               "for women's-only buyers, is the women's or the men's email better?")
    form, answer = st.columns([1.1, 1], gap="large")
    with form:
        group = r["group_baselines"][WHO[st.selectbox("Customers in the test", list(WHO), key="pick_who")]]
        one, two = st.columns(2)
        now = one.selectbox("Current experience", ["Men's email", "Women's email", "No email"], key="pick_now")
        new = two.selectbox("New experience", [x for x in ("Women's email", "Men's email", "No email") if x != now], key="pick_new")
        by_spend = st.radio("Measured on", ["Spend per customer", "Visit rate"], key="pick_test_metric", horizontal=True) == "Spend per customer"
        if by_spend:
            st.session_state.setdefault("pick_mde_spend", 0.50)
            mde = st.slider("Smallest difference worth detecting, per customer", 0.10, 2.00, step=0.05, format="$%.2f", key="pick_mde_spend")
        else:
            st.session_state.setdefault("pick_mde_visit", 1.0)
            mde = st.slider("Smallest difference worth detecting, percentage points", 0.5, 5.0, step=0.1, format="%.1f", key="pick_mde_visit") / 100
        st.session_state.setdefault("pick_power", "80%")
        st.session_state.setdefault("pick_alpha", "5%")
        power = int(st.radio("Chance of detecting it (power)", ["70%", "80%", "90%", "95%"], key="pick_power", horizontal=True)[:-1]) / 100
        alpha = int(st.radio("Chance of a false alarm (significance level)", ["1%", "5%", "10%"], key="pick_alpha", horizontal=True)[:-1]) / 100
    a, b = group[ARM[now]], group[ARM[new]]

    def size(d):
        return n_per_arm_means(a["sd"], b["sd"], d, alpha, power) if by_spend else n_per_arm_rates(a["visit"], d, alpha, power)

    n, available = size(mde), sum(x["n"] for x in group.values())
    basis = (f"Baseline {money(a['spend'])} per customer; standard deviations {money(a['sd'])} and {money(b['sd'])}." if by_spend
             else f"Baseline visit rate {percent(a['visit'])}.")
    with answer:
        st.html(f'<div class="num">{n:,}</div><p class="txt mut">customers in each of two groups</p><p class="txt mut sm">{2 * n:,} in total, which is '
                f"{2 * n / available:.1f} times the {available:,} such customers in this file. {basis} The data has no weekly volume, so run time can't be estimated.</p>")
        grid = [x / 20 for x in range(4, 41)] if by_spend else [x / 1000 for x in range(5, 51)]
        st.altair_chart(charts.size_by_difference(pd.DataFrame({"mde": grid, "n": [size(d) for d in grid]}), pd.DataFrame({"mde": [mde], "n": [n]}),
                                                  "$.2f" if by_spend else ".1%"), theme=None, width="stretch")
        st.html('<p class="txt mut sm">Halving the difference you want to detect takes about four times as many customers.</p>')
    ui.note(f"<b>What the proposed test can settle.</b> {test['n_per_arm']:,} women's-only buyers per group is enough only if a gap below "
            f"{money(test['planned_diff'])} would not change the decision. The held-out half showed a gap of {money(test['held_out_gap'])}, and a test that size "
            f"would detect a true gap like it about {test['power_at_held_out_gap']:.0%} of the time. Reliable detection needs about {round(test['n_for_held_out_gap'], -2):,} "
            f"per group. {money(test['held_out_gap'])} is not a forecast: the other half pointed the opposite way. A result that isn't significant "
            "would not prove that targeting has no value.")
    ui.note(f"The sizes assume the spread of spending stays the same. If the gain comes from more buyers, spread rises too: in simulation, {test['n_per_arm']:,} per group "
            f"detected a {money(test['planned_diff'])} gap about {test['simulated_power']['planned']:.0%} of the time, not 80%. Allow some extra.")

ui.section_gap()
floor = ceil(100 * c.BASE_COST / (everyone["mens_all"]["incremental_spend"] / 1000))
ui.findings([
    ("", "Margin and cost are assumed", f"At a {c.BASE_MARGIN:.0%} margin, the best estimate turns to a loss above {money(even)} per send. "
     f"At {money(c.BASE_COST)} per send, it does so below a margin of about {floor}%."),
    ("", "Unsubscribes were not measured", "Include their value in the cost per send."),
    ("", "The effect is from 2008", "Keep a no-email group in the first send to measure it again."),
], title="Risks to accept before sending")
