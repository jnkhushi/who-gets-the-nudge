"""Data rules, SQL against Python, the split, and policy arithmetic."""
import numpy as np
import pandas as pd
import pytest

import run_analysis
from nudge import config as c, data, policy, stats


def test_file_shape_and_arm_counts(df):
    assert len(df) == 64_000
    assert df.arm.value_counts().to_dict() == {"mens": 21307, "womens": 21387, "none": 21306}


def test_split_is_even_within_arm_and_reproducible(df):
    share = df.groupby("arm").half.apply(lambda s: (s == "A").mean())
    assert (abs(share - 0.5) < 0.001).all()
    assert (data.split_half(df.arm) == df.half.to_numpy()).all()


def test_integrity_rules_all_hold(df):
    rules = data.run_sql(data.connect(df), "01_assignment_and_validity.sql")["integrity_checks"].set_index("rule").failing_rows
    assert (rules.drop("surplus copies of identical rows") == 0).all()
    raw = df[["recency", "history_segment", "history", "mens", "womens", "zip_code", "newbie", "channel", "segment",
              "visit", "conversion", "spend"]]
    assert rules["surplus copies of identical rows"] == raw.duplicated().sum()


def test_sql_metrics_use_every_assigned_customer_as_denominator(df):
    sql = data.run_sql(data.connect(df), "02_arm_metrics.sql")["arm_metrics"].set_index("arm")
    for arm, g in df.groupby("arm"):
        assert sql.loc[arm, "spend_per_customer"] == pytest.approx(g.spend.sum() / len(g))
        assert sql.loc[arm, "conversion_rate"] == pytest.approx((g.spend > 0).sum() / len(g))


def test_sql_segments_match_python(df):
    sql = data.run_sql(data.connect(df), "03_segment_analysis.sql")["segment_effects"]
    py = stats.segment_effects(df[df.half == "B"], ["affinity", "customer_type"])
    py = py[py.metric == "spend"].set_index(["level", "arm"])["diff"]
    got = sql[sql.half == "B"].set_index(["level", "arm"]).spend_diff
    assert got.sort_index().to_numpy() == pytest.approx(py.sort_index().to_numpy())


@pytest.mark.parametrize("margin,cost", [(0.4, 0.1), (0.2, 0.5)])
def test_sql_policy_value_matches_python(df, cells, margin, cost):
    sql = data.run_sql(data.connect(df), "04_policy_value.sql", margin=margin, cost=cost)["policy_value"]
    py = policy.PolicyValue(cells[cells.half == "B"], n_boot=10).table(margin, cost).set_index("policy")
    for r in sql.itertuples():
        assert r.profit_per_1000 == pytest.approx(py.loc[r.policy, "profit"])


def test_policy_value_by_hand():
    # One buyer in four at $8 with the men's email, nothing otherwise: +$2 per customer.
    rows = [("B", g, a, s, n) for g in policy.GROUPS for a, s, n in
            [("mens", 8.0, 1), ("mens", 0.0, 3), ("womens", 0.0, 4), ("none", 0.0, 4)]]
    pv = policy.PolicyValue(pd.DataFrame(rows, columns=["half", "affinity", "arm", "spend", "customers"]), n_boot=50)
    t = pv.table(margin=0.5, cost=0.25).set_index("policy").profit
    assert t["mens_all"] == pytest.approx(1000 * (0.5 * 2 - 0.25))
    assert t["womens_all"] == pytest.approx(-250)
    assert t["no_email"] == 0
    assert t["selective"] == pytest.approx(1000 * (2 / 3) * 0.75)
    assert pv.break_even_cost("mens_all", 0.5) == pytest.approx(1.0)


def test_learned_rule_uses_half_a_and_declines_when_sends_are_expensive(df):
    a = df[df.half == "A"]
    assert set(policy.learn_rule(a).values()) == {"mens"}
    assert set(policy.learn_rule(a, cost=5).values()) == {"none"}


def test_planned_rule_is_the_same_policy_as_emailing_everyone(results):
    assert results["learned_rule"] == policy.POLICIES["mens_all"]["rule"]


def test_lead_power_describes_the_published_lead(df, results):
    fresh = run_analysis.lead_power(df)
    for sample, key in (("held_out", "policy_b"), ("all", "policy_all")):
        saved, m = results["lead_power"][sample], next(p for p in results[key] if p["policy"] == "matched")
        assert saved == pytest.approx(fresh[sample])
        assert saved["lead"] == pytest.approx(m["vs_reference"])
        assert 2 * 1.96 * saved["se"] == pytest.approx(m["vs_hi"] - m["vs_lo"], rel=0.05)  # normal theory against the bootstrap
        assert saved["detectable"] > saved["lead"]


def test_next_test_is_consistent_with_the_planned_size(df, results):
    saved, fresh = results["next_test"], run_analysis.next_test(df)
    assert saved["n_per_arm"] == fresh["n_per_arm"] == next(
        s["n_per_arm"] for f in results["follow_up"] if f["policy"] == "matched" for s in f["sizes"] if s["mde"] == 0.5)
    assert saved["power_at_held_out_gap"] == pytest.approx(fresh["power_at_held_out_gap"])
    assert saved["simulated_power"] == pytest.approx(fresh["simulated_power"])
    assert saved["held_out_gap"] == pytest.approx(-results["creative_by_half"]["B"]["diff"])


def test_lift_gap_intervals_include_zero_so_neither_metric_is_said_to_grow_faster(results):
    assert all(x["lo"] < 0 < x["hi"] for x in results["lift_gap"])


def test_confirmatory_interaction_equals_difference_of_differences(df):
    b = df[df.half == "B"]
    m = b[b.affinity.isin(["womens_only", "mens_only"])].groupby(["affinity", "arm"]).visit.mean()
    dd = (m["womens_only", "womens"] - m["womens_only", "none"]) - (m["mens_only", "womens"] - m["mens_only", "none"])
    assert run_analysis.confirm_segments(b).set_index("id").loc["S1", "diff"] == pytest.approx(dd)


def test_saved_results_match_a_fresh_calculation(df, results):
    saved = pd.DataFrame(results["effects"])
    fresh = stats.effect_table(df, n_boot=200)
    for col in ("diff", "lo", "hi", "p_holm"):
        assert saved[col].to_numpy() == pytest.approx(fresh[col].to_numpy())
    assert results["n_boot"] == c.N_BOOT
    assert np.all(saved.boot_lo < saved["diff"]) and np.all(saved["diff"] < saved.boot_hi)
