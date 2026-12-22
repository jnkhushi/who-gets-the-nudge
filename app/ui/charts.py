"""Interactive line charts, coloured from the active theme."""
import altair as alt
import pandas as pd

from ui.theme import POLICY_TOKEN, token


def _finish(chart, height):
    font = "IBM Plex Sans"
    return (chart.properties(height=height).configure(background="transparent", font=font).configure_view(stroke=None)
            .configure_axis(labelColor=token("ink2"), titleColor=token("ink2"), gridColor=token("grid"), domain=False, ticks=False,
                            labelFontSize=12, titleFontSize=12, titleFontWeight="normal", labelPadding=8, titlePadding=10)
            .configure_legend(labelColor=token("ink"), labelFontSize=12.5, symbolStrokeWidth=3, labelLimit=320))


def profit_by_cost(lines, selected, cost):
    """lines: policy, label, cost, profit, lo, hi, interval (as text). The selected policy's interval is shaded."""
    names = lines.drop_duplicates("policy")
    scale = alt.Scale(domain=list(names.label), range=[token(POLICY_TOKEN[p]) for p in names.policy])
    x = alt.X("cost:Q", title="Cost per send", axis=alt.Axis(format="$.2f", grid=False, tickCount=6))
    y = alt.Y("profit:Q", title="Profit per 1,000 customers", axis=alt.Axis(format="$,.0f", tickCount=6))
    area = alt.Chart(lines[lines.policy == selected]).mark_area(opacity=0.16, color=token(POLICY_TOKEN[selected]), tooltip=None).encode(
        x=x, y=alt.Y("lo:Q", title="Profit per 1,000 customers"), y2="hi:Q", tooltip=alt.value(None))
    line = alt.Chart(lines).mark_line().encode(
        x=x, y=y, tooltip=alt.value(None), color=alt.Color("label:N", scale=scale, sort=None, legend=alt.Legend(orient="bottom", columns=1, title=None)),
        strokeWidth=alt.condition(alt.datum.policy == selected, alt.value(3), alt.value(1.5)),
        opacity=alt.condition(alt.datum.policy == selected, alt.value(1), alt.value(0.6)))
    hits = alt.Chart(lines).mark_point(size=420, opacity=0, filled=True).encode(x=x, y=y, tooltip=[
        alt.Tooltip("label:N", title="Policy"), alt.Tooltip("cost:Q", title="Cost per send", format="$.2f"),
        alt.Tooltip("profit:Q", title="Profit per 1,000", format="$,.0f"), alt.Tooltip("interval:N", title="95% interval")])
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=token("ink3")).encode(y="y:Q", tooltip=alt.value(None))
    now = alt.Chart(pd.DataFrame({"x": [cost]})).mark_rule(color=token("ink2"), strokeDash=[4, 4]).encode(x="x:Q", tooltip=alt.value(None))
    return _finish(alt.layer(area, zero, now, line, hits), 380)


def size_by_difference(curve, picked, fmt):
    """curve: mde, n. picked: one-row frame for the chosen difference."""
    x = alt.X("mde:Q", title="Smallest difference to detect", scale=alt.Scale(nice=False, zero=False), axis=alt.Axis(format=fmt, grid=False, tickCount=5, labelFlush=False))
    y = alt.Y("n:Q", title="Customers per group", axis=alt.Axis(format="~s", tickCount=5))
    hint = [alt.Tooltip("mde:Q", title="Difference", format=fmt), alt.Tooltip("n:Q", title="Customers per group", format=",")]
    base = alt.Chart(curve).encode(x=x, y=y)
    dot = alt.Chart(picked).mark_point(filled=True, size=110, opacity=1, color=token("ink")).encode(x=x, y=y, tooltip=hint)
    return _finish(alt.layer(base.mark_line(strokeWidth=2, color=token("ink3")).encode(tooltip=alt.value(None)), base.mark_point(size=160, opacity=0, filled=True).encode(tooltip=hint), dot), 240)
