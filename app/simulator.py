import altair as alt
import pandas as pd
import streamlit as st

from common import c, dollars, interval_chart, md, policy_value

st.title("Which sending policy earns the most?")
st.markdown("Margin and cost are **your assumptions**; the experiment recorded neither. Move them and see whether the choice changes.")
a, b, d = st.columns([1, 1, 1.2])
margin = a.slider("Margin on spend (%)", 5, 80, int(c.BASE_MARGIN * 100), 5, key="margin") / 100
cost = b.slider("All-in cost per send ($)", 0.0, 1.0, c.BASE_COST, 0.01, format="$%.2f", key="cost",
                help="Include creative and the cost of people unsubscribing, not only the delivery fee.")
sample = d.radio("Customers used", ["Held-out half", "All 64,000"], horizontal=True, key="sample",
                 help="The two targeted policies were designed on the other half, so the held-out half is the fair test of them. "
                      "Sending one email to everyone needed no design, so all customers give its best estimate.")
pv = policy_value(sample == "Held-out half")
t = pv.table(margin, cost)
best = t.loc[t.profit.idxmax()]

if best.policy == "no_email":
    st.warning("**Send nothing.** Every email policy loses money at these assumptions.")
elif best.lo <= 0:
    st.info(md(f"**{best.label}** has the highest estimate, {dollars(best.profit)} per 1,000 customers, but its interval includes zero. "
               "The data cannot rule out a loss."))
else:
    beats = best.policy == "mens_all" or best.vs_lo > 0
    (st.success if beats else st.info)(md(f"**{best.label}** has the highest estimate, {dollars(best.profit)} per 1,000 customers, and is profitable against sending "
                  "nothing." + ("" if beats else " It is **not clearly better** than the men's email to everyone: the interval for the "
                                f"difference runs from {dollars(best.vs_lo)} to {dollars(best.vs_hi)}, so an advantage is not shown.")))

st.altair_chart(interval_chart(t.rename(columns={"profit": "diff"}), "label", "Profit per 1,000 customers against sending nothing ($)",
                               ",.0f", height=250, sort=list(t.label)), width="stretch")

def verdict(x):
    if x.policy == "no_email":
        return "Baseline"
    return "Profitable" if x.lo > 0 else "Loses money" if x.hi < 0 else "Uncertain"

st.dataframe(pd.DataFrame({
    "Policy": t.label, "Emailed": t.share_emailed.map("{:.0%}".format),
    "Profit per 1,000": t.profit.map(dollars),
    "95% interval": [f"{dollars(x)} to {dollars(y)}" for x, y in zip(t.lo, t.hi)],
    "Verdict": t.apply(verdict, axis=1),
    "Against men's to all": [("—" if k == "mens_all" else f"{dollars(v)} ({dollars(x)} to {dollars(y)})")
                              for k, v, x, y in zip(t.policy, t.vs_reference, t.vs_lo, t.vs_hi)],
}), hide_index=True, width="stretch")

st.subheader("How sensitive is each policy to the cost of a send?")
ks = [i / 100 for i in range(0, 101, 5)]
line = pd.DataFrame([dict(Policy=x, cost=k, profit=1000 * (margin * s / 1000 - k * e)) for k in ks
                     for x, s, e in zip(t.label, t.incremental_spend, t.share_emailed)])
chart = alt.Chart(line).mark_line(strokeWidth=2).encode(
    x=alt.X("cost", title="Cost per send ($)", axis=alt.Axis(format="$.2f")),
    y=alt.Y("profit", title="Profit per 1,000 customers ($)"),
    color=alt.Color("Policy", sort=list(t.label), legend=alt.Legend(orient="bottom", columns=2, labelLimit=320, title=None),
                    scale=alt.Scale(domain=list(t.label), range=["#257de0", "#f47230", "#8a8a8a", "#00b894", "#6a4ce2"])),
    tooltip=["Policy", alt.Tooltip("cost", format="$.2f"), alt.Tooltip("profit", format=",.0f")])
now = alt.Chart(pd.DataFrame({"x": [cost]})).mark_rule(strokeDash=[6, 4], color="#666666").encode(x="x")
st.altair_chart((chart + now).properties(height=420), width="stretch")
st.caption("Point estimates only. The dashed line marks the cost chosen above.")
