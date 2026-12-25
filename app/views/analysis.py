"""How each email changed behaviour, and how sure we can be."""
import pandas as pd
import streamlit as st

from ui import components as ui
from ui.data import BREAK_EVEN_SPEND, c, effect, require_results
from ui.format import MINUS, lift, money, p_value, percent, points, signed, span

r = require_results()
ui.page_title("Experiment analysis", "How each email changed behaviour, and how sure we can be.")
a, b, _ = st.columns([1, 1, 1.6])
metric = {"Spend": "spend", "Visits": "visit", "Conversion": "conversion"}[a.radio("Outcome", ["Spend", "Visits", "Conversion"], key="pick_metric", horizontal=True)]
relative = b.radio("Show effect as", ["Difference", "Percentage lift"], key="pick_scale", horizontal=True) == "Percentage lift"

name = c.METRICS[metric].lower()
fmt = lift if relative else money if metric == "spend" else (lambda v: points(v, 1 if metric == "visit" else 2))
rows = []
for arm in c.EMAILS:
    e = effect(metric, arm)
    v, lo, hi = (e["rel_lift"], e["rel_lo"], e["rel_hi"]) if relative else (e["diff"], e["lo"], e["hi"])
    rows.append(dict(label=c.ARMS[arm], sub="against no email", value=v, lo=lo, hi=hi, color=arm, key=True,
                     detail=f"{e['n_treat']:,} emailed, {e['n_control']:,} not emailed"))
if metric == "spend" and not relative:
    mw = r["mens_vs_womens"]
    rows.append(dict(label="Men's against women's", sub="descriptive comparison", value=mw["diff"], lo=mw["lo"], hi=mw["hi"], color="ink2",
                     detail="Planned as descriptive, outside the six corrected tests"))
domain, ticks = ((0, 2), [0, .5, 1, 1.5, 2]) if relative else {
    "spend": ((0, 1.2), [0, .2, .4, .6, .8, 1, 1.2]), "visit": ((0, .09), [0, .02, .04, .06, .08]),
    "conversion": ((0, .009), [0, .002, .004, .006, .008])}[metric]
with st.container(key="panel_effect"):
    ui.heading(f"Effect on {name}", ("Primary metric. " if metric == c.PRIMARY else "Secondary metric. ") + "Dots are estimates and lines are "
               + ui.tip("95% intervals", "A range that would contain the true effect in about 95 of 100 repeats of this experiment.") + "."
               + ("" if metric == "spend" and not relative else " The men's against women's comparison was planned for the difference in spend only."))
    ui.interval_plot(rows, domain, ticks, fmt, "Lift against no email" if relative else f"Difference in {name}")
    if relative and metric != "conversion":
        gaps = {x["arm"]: x for x in r["lift_gap"]}
        gap = lambda a: f"{gaps[a]['gap'] * 100:.0f} points ({span(gaps[a]['lo'] * 100, gaps[a]['hi'] * 100, lambda v: f'{v:.0f}'.replace('-', MINUS))})"
        ui.note("<b>Did spend grow faster than visits?</b> The data can't say. The estimated lift in spend is larger than the lift in visits by "
                f"{gap('mens')} for the men's email and {gap('womens')} for the women's, and both 95% intervals include zero.")

ui.section_gap()
left, right = st.columns(2, gap="large")
arms = {x["arm"]: x for x in r["arms"]}
with left:
    ui.heading("From visit to purchase", "Share of each group reaching each step. The two charts use different scales.")
    for title, col, digits, top in (("Visited the site", "visit_rate", 1, .2), ("Bought something", "conversion_rate", 2, .0137)):
        st.html(f'<p class="txt sm"><b>{title}</b></p>')
        ui.bars([(c.ARMS[k], arms[k][col], percent(arms[k][col], digits), k) for k in ("mens", "womens", "none")], top)
with right:
    ui.heading("Statistically clear is not the same as worth sending",
               f"A send costing {money(c.BASE_COST)} at a {c.BASE_MARGIN:.0%} margin needs {money(BREAK_EVEN_SPEND)} of extra spend to pay for itself.")

    def reading(e, bar):
        return ui.evidence("yes", "Yes, whole interval") if e["lo"] > bar else ui.evidence("no", "No") if e["hi"] < bar else ui.evidence("half", "Can't tell")

    ui.table([("Email", ""), ("More than zero?", "l"), (f"More than {money(BREAK_EVEN_SPEND)}?", "l")],
             [[ui.key(k) + c.ARMS[k], reading(effect("spend", k), 0), reading(effect("spend", k), BREAK_EVEN_SPEND)] for k in c.EMAILS])
    ui.note(f"The women's email did raise spend. Its interval starts at {money(effect('spend', 'womens')['lo'])}, so the data cannot rule out "
            "that it costs more than it earns.")

ui.section_gap()
ui.heading("All six planned tests", ui.tip("Holm-adjusted p-values", "Each p-value is made stricter to allow for testing six things at once.")
           + " allow for testing six things at once. Below 0.05 counts as statistically clear.")


def cells(e):
    spend = e["metric"] == "spend"
    level = money if spend else (lambda v: percent(v, 2))
    diff = money if spend else (lambda v: points(v, 2))
    return [c.METRICS[e["metric"]], ui.key(e["arm"]) + c.ARMS[e["arm"]], level(e["mean_treat"]), f'<span class="mut">{level(e["mean_control"])}</span>',
            f'<span class="big">{signed(diff(e["diff"]))}</span>', f'<span class="mut">{span(e["lo"], e["hi"], diff)}</span>', lift(e["rel_lift"]), p_value(e["p_holm"])]


ui.table([("Outcome", ""), ("Email", "l"), ("Email group", ""), ("No email", ""), ("Difference", ""), ("95% interval", ""), ("Lift", ""), ("p, Holm-adjusted", "")],
         [cells(e) for e in r["effects"]])

ui.section_gap()
with st.expander("Were the groups alike before the send?"):
    st.html(f'<p class="txt mut">Gaps are in standard deviations; above 0.1 would be a concern. A joint test of all traits gives p = {r["omnibus"]["p"]:.2f}.</p>')
    label = lambda s: s.replace("history_segment_", "Past-year spend: ").replace("zip_code_", "Area: ").replace("channel_", "Channel: ").replace("_", " ").capitalize()
    ui.table([("Trait", ""), ("No email", ""), ("Men's email", ""), ("Women's email", ""), ("Men's gap", ""), ("Women's gap", "")],
             [[label(b["covariate"]), f"{b['control_mean']:,.3f}", f"{b['mens_mean']:,.3f}", f"{b['womens_mean']:,.3f}", f"{b['mens_smd']:+.3f}", f"{b['womens_smd']:+.3f}"]
              for b in r["balance"]])
with st.expander("Did adjusting for customer history sharpen the result?"):
    st.html('<p class="txt mut">Barely. The file has no spending from the weeks just before the send, and yearly history says little about a two-week '
            "window. The unadjusted numbers stay the headline. The method is called CUPED.</p>")
    cu = pd.DataFrame(r["cuped"]).query("version == 'All pre-treatment'")
    show = lambda x, v: money(v, 3) if x.metric == "spend" else points(v, 3)
    ui.table([("Outcome", ""), ("Email", "l"), ("Unadjusted", ""), ("Adjusted", ""), ("Variance removed", ""), ("Change in interval width", "")],
             [[c.METRICS[x.metric], ui.key(x.arm) + c.ARMS[x.arm], show(x, x.raw_diff), show(x, x.adj_diff), f"{x.variance_reduction:.2%}", f"{x.ci_width_change:+.2%}"]
              for x in cu.itertuples()])
