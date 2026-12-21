import altair as alt
import pandas as pd
import streamlit as st

from common import md, results
from nudge.power import n_per_arm_means, n_per_arm_rates

base = results()["group_baselines"]
WHO = {"womens_only": "Women's-only buyers", "mens_only": "Men's-only buyers", "both": "Buyers of both lines", "all": "All customers"}
ARM = {"mens": "Men's email", "womens": "Women's email", "none": "No email"}

st.title("How large should the next test be?")
st.markdown("Uses the averages and spread measured in this experiment. The default is the open question from the readout: "
            "for customers who only bought women's items, is the women's or the men's email better?")
a, b, d = st.columns(3)
who = a.selectbox("Customers in the test", list(WHO), format_func=WHO.get, key="who")
arm1 = b.selectbox("Current experience", list(ARM), format_func=ARM.get, key="arm1")
arm2 = d.selectbox("New experience", [x for x in ("womens", "mens", "none") if x != arm1], format_func=ARM.get, key="arm2")
metric = a.radio("Metric", ["Spend per customer", "Visit rate"], horizontal=True, key="metric")
alpha = b.select_slider("Significance level (two-sided)", [0.01, 0.05, 0.10], 0.05, key="alpha")
power = d.select_slider("Power", [0.7, 0.8, 0.9, 0.95], 0.8, format_func="{:.0%}".format, key="power")
b1, b2 = base[who][arm1], base[who][arm2]

if metric.startswith("Spend"):
    mde = st.slider("Smallest difference worth detecting (dollars per customer)", 0.10, 2.00, 0.50, 0.05, key="mde_spend")
    size = lambda m: n_per_arm_means(b1["sd"], b2["sd"], m, alpha, power)
    grid, fmt = [x / 20 for x in range(4, 41)], "$.2f"
    st.caption(md(f"Baseline ${b1['spend']:.2f} per customer; standard deviations ${b1['sd']:.2f} and ${b2['sd']:.2f}."))
else:
    pts = st.slider("Smallest difference worth detecting (percentage points)", 0.5, 5.0, 1.0, 0.1, key="mde_visit")
    mde = pts / 100
    size = lambda m: n_per_arm_rates(b1["visit"], m, alpha, power)
    grid, fmt = [x / 1000 for x in range(5, 51)], ".1%"
    st.caption(f"Baseline visit rate {b1['visit']:.1%}.")

n = size(mde)
available = sum(v["n"] for v in base[who].values())
x, y, z = st.columns(3)
x.metric("Customers per group", f"{n:,}")
y.metric("Customers in total", f"{2 * n:,}")
z.metric("Size against this file", f"{2 * n / available:.1f}×", help=f"This file has {available:,} such customers across all three groups.")

curve = pd.DataFrame({"mde": grid, "n": [size(m) for m in grid]})
line = alt.Chart(curve).mark_line(strokeWidth=2, color="#257de0").encode(
    x=alt.X("mde", title="Smallest difference to detect", axis=alt.Axis(format=fmt)), y=alt.Y("n", title="Customers per group"),
    tooltip=[alt.Tooltip("mde", title="Difference", format=fmt), alt.Tooltip("n", title="Per group", format=",")])
dot = alt.Chart(pd.DataFrame({"mde": [mde], "n": [n]})).mark_point(filled=True, size=130, color="#257de0", opacity=1).encode(x="mde", y="n")
st.altair_chart((line + dot).properties(height=300), width="stretch")
st.markdown("Halving the difference you want to detect takes about four times as many customers. "
            "The file has no information on weekly send volume, so this page does not estimate how long a test would run.")
