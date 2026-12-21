import pandas as pd
import streamlit as st

from common import c, dollars, interval_chart, md, p_text, results

r = results()
eff = pd.DataFrame(r["effects"])
eff["Email"] = eff.arm.map(c.ARMS)
spend = eff[eff.metric == "spend"].set_index("arm")
pol = pd.DataFrame(r["policy_all"]).set_index("policy")
pol_b = pd.DataFrame(r["policy_b"]).set_index("policy")

st.title("Which customers should get the email?")
st.markdown(md(
    f"**Send the men's email to everyone, as long as a send costs less than about "
    f"{dollars(r['cost_ceiling']['mens_all'], 2)}.** It added {dollars(spend.loc['mens', 'diff'], 2)} of spend per customer over two "
    f"weeks (95% interval {dollars(spend.loc['mens', 'lo'], 2)} to {dollars(spend.loc['mens', 'hi'], 2)}). Matching the email to past "
    f"purchases was not shown to earn more. The cost limit assumes a {c.BASE_MARGIN:.0%} margin, which is not in the data."))
st.caption("Hillstrom MineThatData e-mail test, 2008: 64,000 customers, each assigned at random to one of three groups.")

st.subheader("What each email changed")
units = {"spend": (1, "Extra spend ($)", ".2f"), "visit": (100, "Extra visits (points)", ".1f"),
         "conversion": (100, "Extra buyers (points)", ".2f")}
for col, (metric, (scale, title, fmt)) in zip(st.columns(3), units.items()):
    d = eff[eff.metric == metric].copy()
    d[["diff", "lo", "hi"]] *= scale
    with col:
        st.markdown(f"**{c.METRICS[metric]}**" + (" (primary)" if metric == c.PRIMARY else ""))
        st.altair_chart(interval_chart(d, "Email", title, fmt, color="Email"), width="stretch")
st.caption("Dots are estimates against the no-email group; lines are 95% intervals; the dashed line is no effect. "
           "Below, p-values are Holm-adjusted for six tests; unadjusted ones are in the notebook.")

t = eff.copy()
rate = t.metric != "spend"
def show(v, is_rate, signed=False):
    s = "+" if signed and v > 0 else ""
    return f"{s}{v * 100:.2f}" + (" pts" if signed else "%") if is_rate else f"{s}{dollars(v, 2)}"
st.dataframe(pd.DataFrame({
    "Metric": t.metric.map(c.METRICS), "Email": t.Email,
    "Email group": [show(v, k) for v, k in zip(t.mean_treat, rate)],
    "No email": [show(v, k) for v, k in zip(t.mean_control, rate)],
    "Difference": [show(v, k, True) for v, k in zip(t["diff"], rate)],
    "95% interval": [f"{show(a, k, True).removesuffix(' pts')} to {show(b, k, True)}" for a, b, k in zip(t.lo, t.hi, rate)],
    "Relative lift": t.rel_lift.map("{:+.0%}".format), "p (Holm)": t.p_holm.map(p_text),
}), hide_index=True, width="stretch")

st.subheader("Can the experiment be trusted?")
bal = pd.DataFrame(r["balance"])
worst = bal[["mens_smd", "womens_smd"]].abs().max().max()
sizes = {x["arm"]: f"{x['customers']:,}" for x in r["validity"]["arm_counts"]}
b, d = st.columns(2)
b.metric("Sample ratio mismatch test", f"p = {r['srm']['p']:.2f}", help="Below 0.001 would mean the split itself is broken.")
d.metric("Largest gap in any customer trait", f"{worst:.3f} SD", help="Standardised mean difference. Above 0.1 would be a concern.")
st.markdown(f"Group sizes are {sizes['mens']} (men's), {sizes['womens']} (women's) and {sizes['none']} (no email), which is what a "
            "one-third split should give. Customers looked alike before the send.")
with st.expander("Balance on every pre-send customer trait"):
    st.dataframe(bal.rename(columns={"covariate": "Trait", "control_mean": "No email", "mens_mean": "Men's email",
        "womens_mean": "Women's email", "mens_smd": "Men's gap (SD)", "womens_smd": "Women's gap (SD)"}).round(3),
        hide_index=True, width="stretch")

st.subheader("Did it work better for some customers?")
conf = pd.DataFrame(r["confirm"])
g = conf.assign(**{x: conf[x] * 100 for x in ("diff", "lo", "hi")})
st.altair_chart(interval_chart(g, "label", "Difference between groups in extra visits (percentage points)", ".1f",
                               height=190, sort=None), width="stretch")
st.markdown("These three comparisons were written down after looking at half the customers, then tested on the other half. "
            "Past purchases change who **visits**. New and established customers were not shown to differ. "
            "No comparison showed a difference in **spend**, which is what pays for the send.")
st.dataframe(pd.DataFrame({
    "Comparison": conf.label, "Visit gap (pts)": (conf["diff"] * 100).map("{:+.1f}".format), "p after Holm": conf.p_holm.map(p_text),
    "Spend gap": conf.spend_diff.map(lambda v: dollars(v, 2)),
    "Spend gap 95% interval": [f"{dollars(x, 2)} to {dollars(y, 2)}" for x, y in zip(conf.spend_lo, conf.spend_hi)],
}), hide_index=True, width="stretch")

st.subheader("Did adjusting for customer history sharpen the result?")
cu = pd.DataFrame(r["cuped"])
cu = cu[cu.version == "All pre-treatment"]
sc = [1 if m == "spend" else 100 for m in cu.metric]
st.dataframe(pd.DataFrame({
    "Metric": cu.metric.map(c.METRICS), "Email": cu.arm.map(c.ARMS),
    "Unadjusted": [f"{v * k:.2f}" for v, k in zip(cu.raw_diff, sc)], "CUPED-adjusted": [f"{v * k:.2f}" for v, k in zip(cu.adj_diff, sc)],
    "Variance removed": cu.variance_reduction.map("{:.2%}".format), "Interval width": cu.ci_width_change.map("{:+.2%}".format),
}), hide_index=True, width="stretch")
st.markdown("Barely. The file has no measure of each customer's spend in the weeks before the send, and yearly history says "
            "little about a two-week window. The unadjusted numbers stay the headline.")

st.subheader("What to keep in mind")
m, mb = pol.loc["mens_all"], pol_b.loc["mens_all"]
st.markdown(md(
    f"- At the base assumptions the men's email earns {dollars(m.profit)} per 1,000 customers (95% interval {dollars(m.lo)} to {dollars(m.hi)}) "
    f"using everyone. On the held-out half alone the interval is {dollars(mb.lo)} to {dollars(mb.hi)}, which includes zero, so it "
    "misses the pre-written rule there. Using everyone was a judgement made after seeing both results.\n"
    "- Results cover two weeks after one send. Repeat sends, unsubscribes and later spending were not measured.\n"
    "- The test is from 2008. Treat the method as current and the size of the effect as something to re-measure."))
