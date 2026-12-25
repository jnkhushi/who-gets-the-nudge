"""Run the whole analysis: data -> SQL -> estimates -> reports/results.json -> figures."""
import json

import numpy as np
import pandas as pd

from nudge import config as c, data, policy, power, stats


def records(df):
    """Rows as plain Python values at full precision (to_json would round tiny p-values to zero)."""
    return [{k: v.item() if hasattr(v, "item") else v for k, v in row.items()} for row in df.to_dict("records")]


def cost_ceiling(pv, key, margin):
    """Highest cost per send at which the 95% interval for profit still stays above zero."""
    draws = pv.profit(key, margin, 0)[1] / 1000 / pv.share_emailed(key)
    return stats.percentile_ci(draws)[0]


def group_baselines(df):
    """Mean and SD per group and arm, used by the power calculator."""
    out = {}
    for name, g in [("all", df), *df.groupby("affinity")]:
        s = g.groupby("arm")
        out[name] = {a: dict(n=int(len(d)), spend=float(d.spend.mean()), sd=float(d.spend.std()),
                             visit=float(d.visit.mean())) for a, d in s}
    return out


def creative_by_half(df):
    """Men's minus women's email, spend, among women's-only buyers: does the winner repeat across halves?"""
    d = df[df.affinity == "womens_only"]
    return {h: stats.welch(g.loc[g.arm == "mens", "spend"], g.loc[g.arm == "womens", "spend"])
            for h, g in [("A", d[d.half == "A"]), ("B", d[d.half == "B"]), ("All", d)]}


def confirm_segments(b):
    """The three locked hypotheses (analysis_plan.md, Version 2), Half B only."""
    tests = [
        ("S1", "Women's email: women's-only vs men's-only buyers", "womens", "affinity", "womens_only", "mens_only"),
        ("S2", "Men's email: buyers of both lines vs everyone else", "mens", "affinity", "both", None),
        ("S3", "Men's email: new vs established customers", "mens", "customer_type", "New", None),
    ]
    rows = []
    for id_, label, arm, col, level, ref in tests:
        r = stats.interaction(b, "visit", arm, col, level, ref)
        s = stats.interaction(b, "spend", arm, col, level, ref)
        rows.append(dict(id=id_, label=label, **r, spend_diff=s["diff"], spend_lo=s["lo"], spend_hi=s["hi"]))
    out = pd.DataFrame(rows)
    out["p_holm"] = stats.holm(out.p)
    return out


def follow_up(df):
    """Sizes for testing each targeted policy against men's-to-everyone, randomising only the customers they treat differently."""
    sd = df.groupby(["affinity", "arm"]).spend.std()
    share = df.affinity.value_counts(normalize=True)
    be = c.BASE_COST / c.BASE_MARGIN  # spend gain that exactly pays for one send
    out = []
    for name, group, a1, a2 in [("selective", "mens_only", "mens", "none"), ("matched", "womens_only", "mens", "womens")]:
        s1, s2 = sd[group, a1], sd[group, a2]
        out.append(dict(policy=name, group=group, arm_1=a1, arm_2=a2, sd_1=float(s1), sd_2=float(s2), share=float(share[group]),
                        sizes=[dict(mde=m, n_per_arm=power.n_per_arm_means(s1, s2, m),
                                    n_whole_base=power.n_per_arm_means(sd_all(df, a1), sd_all(df, a2), m * share[group]))
                               for m in (be, 0.50, 0.75, 1.00)]))
    return out


def lead_power(df):
    """How large a lead for the matched policy each sample could detect, in profit per 1,000 customers.

    The two policies differ only for women's-only buyers and both send one email, so the send cost cancels.
    """
    out = {}
    for name, d in (("held_out", df[df.half == "B"]), ("all", df)):
        g = d[d.affinity == "womens_only"]
        r = stats.welch(g.loc[g.arm == "womens", "spend"], g.loc[g.arm == "mens", "spend"])
        scale = 1000 * c.BASE_MARGIN * len(g) / len(d)
        se = scale * r["se"]
        out[name] = dict(lead=scale * r["diff"], se=se, detectable=power.mde_means(se, 0, 1))
    for r in out.values():  # both samples are asked about the same lead: the held-out estimate
        r["power_at_held_out_lead"] = power.power_for(out["held_out"]["lead"], r["se"])
    return out


def next_test(df, planned=0.50):
    """What the proposed test can and cannot detect among women's-only buyers.

    The held-out gap is a scenario, not a forecast: the other half points the opposite way.
    """
    g = df[df.affinity == "womens_only"]
    base, new = (g.loc[g.arm == a, "spend"].to_numpy(float) for a in c.EMAILS)
    sds = base.std(ddof=1), new.std(ddof=1)
    n = power.n_per_arm_means(*sds, planned)
    gap = -creative_by_half(df)["B"]["diff"]
    se = float(np.hypot(*sds) / np.sqrt(n))
    rng = np.random.default_rng(c.SEED)
    return dict(planned_diff=planned, n_per_arm=n, held_out_gap=gap, n_for_held_out_gap=power.n_per_arm_means(*sds, gap),
                power_at_held_out_gap=power.power_for(gap, se),
                simulated_power={k: power.simulated_power(base, new, d, n, rng) for k, d in (("planned", planned), ("held_out_gap", gap))})


def sd_all(df, arm):
    return float(df.loc[df.arm == arm, "spend"].std())


def main():
    df = data.load()
    con = data.connect(df)
    b, a = df[df.half == "B"], df[df.half == "A"]
    validity = data.run_sql(con, "01_assignment_and_validity.sql")
    arms = data.run_sql(con, "02_arm_metrics.sql")["arm_metrics"]
    segs = data.run_sql(con, "03_segment_analysis.sql")["segment_effects"]
    sql_policy = data.run_sql(con, "04_policy_value.sql", margin=c.BASE_MARGIN, cost=c.BASE_COST)["policy_value"]

    chi2, p = stats.srm_test(validity["arm_counts"].customers)
    cell_df = policy.cells(df)
    cell_df.to_csv(c.CELLS_CSV, index=False, lineterminator="\n")
    pv_b = policy.PolicyValue(cell_df[cell_df.half == "B"])
    pv_all = policy.PolicyValue(cell_df)
    m, w = (df.loc[df.arm == x, "spend"] for x in c.EMAILS)
    grid = pv_b.grid()
    results = dict(
        seed=c.SEED, n_boot=c.N_BOOT, n=len(df),
        validity={k: records(v) for k, v in validity.items()},
        srm=dict(chi2=chi2, p=p), omnibus=stats.omnibus_balance(df), balance=records(stats.balance_table(df)),
        arms=records(arms), effects=records(stats.effect_table(df)),
        mens_vs_womens=stats.welch(m, w), lift_gap=records(stats.lift_gap(df)), cuped=records(stats.cuped_table(df)),
        segments=records(segs), segment_effects_b=records(stats.segment_effects(b, ["affinity", "customer_type"])),
        confirm=records(confirm_segments(b)),
        learned_rule=policy.learn_rule(a), policy_b=records(pv_b.table()), policy_all=records(pv_all.table()),
        policy_sql=records(sql_policy), grid=records(grid),
        break_even={k: float(pv_all.break_even_cost(k, c.BASE_MARGIN)) for k in ("mens_all", "womens_all")},
        follow_up=follow_up(df), lead_power=lead_power(df), next_test=next_test(df),
        cost_ceiling={k: cost_ceiling(pv_all, k, c.BASE_MARGIN) for k in ("mens_all", "womens_all")},
        group_baselines=group_baselines(df), creative_by_half=creative_by_half(df),
    )
    c.RESULTS_JSON.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")
    return results


if __name__ == "__main__":
    r = main()
    from nudge import charts
    charts.build_all(r)
    print("Wrote", c.RESULTS_JSON.relative_to(c.ROOT), "and", len(list(c.FIGURES.glob("*.png"))), "figures")
