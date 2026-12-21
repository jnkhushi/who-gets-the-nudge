"""Value of a sending policy: margin on the extra spend, minus the cost of the sends."""
import numpy as np
import pandas as pd

from . import config as c
from .stats import boot_means, percentile_ci

GROUPS = ["mens_only", "womens_only", "both"]
POLICIES = {
    "mens_all": {"label": "Men's email to everyone", "rule": dict.fromkeys(GROUPS, "mens")},
    "womens_all": {"label": "Women's email to everyone", "rule": dict.fromkeys(GROUPS, "womens")},
    "no_email": {"label": "No email", "rule": dict.fromkeys(GROUPS, "none")},
    "selective": {"label": "Men's email, skip men's-only buyers",
                  "rule": {"mens_only": "none", "womens_only": "mens", "both": "mens"}},
    "matched": {"label": "Email matched to past purchases",
                "rule": {"mens_only": "mens", "womens_only": "womens", "both": "mens"}},
}


def learn_rule(df, margin=c.BASE_MARGIN, cost=c.BASE_COST):
    """Plan v1 rule: per group, the arm with the highest estimated profit; no email if none is positive."""
    m = df.groupby(["affinity", "arm"]).spend.mean()
    rule = {}
    for g in GROUPS:
        profit = {a: margin * (m[g, a] - m[g, "none"]) - cost for a in c.EMAILS}
        best = max(profit, key=profit.get)
        rule[g] = best if profit[best] > 0 else "none"
    return rule


def cells(df):
    """Distinct spend values and counts per group x arm: all the bootstrap needs, no customer rows."""
    return df.groupby(["half", "affinity", "arm", "spend"]).size().rename("customers").reset_index()


class PolicyValue:
    """Incremental spend and send share per policy, with bootstrap draws.

    Built once, then any margin and cost can be applied instantly because profit is linear in both.
    Resampling is stratified by group and arm, and group shares are held at their observed values.
    """

    def __init__(self, cell_df, n_boot=c.N_BOOT, seed=c.SEED):
        rng = np.random.default_rng(seed)
        size = cell_df.groupby("affinity").customers.sum()
        self.weight = (size / size.sum()).to_dict()
        self.n = int(size.sum())
        self.point, self.draws = {}, {}
        for (g, a), d in cell_df.groupby(["affinity", "arm"]):
            x = np.repeat(d.spend.to_numpy(float), d.customers)
            self.point[g, a], self.draws[g, a] = x.mean(), boot_means(x, n_boot, rng)

    def _combine(self, source, rule):
        return sum(self.weight[g] * (source[g, rule[g]] - source[g, "none"]) for g in GROUPS)

    def share_emailed(self, key):
        return sum(self.weight[g] for g in GROUPS if POLICIES[key]["rule"][g] != "none")

    def profit(self, key, margin, cost):
        """(point estimate, bootstrap draws) of profit per 1,000 customers against no email."""
        rule, sent = POLICIES[key]["rule"], self.share_emailed(key)
        return (1000 * (margin * self._combine(self.point, rule) - cost * sent),
                1000 * (margin * self._combine(self.draws, rule) - cost * sent))

    def table(self, margin=c.BASE_MARGIN, cost=c.BASE_COST, reference="mens_all"):
        ref_point, ref_draws = self.profit(reference, margin, cost)
        rows = []
        for key, p in POLICIES.items():
            point, draws = self.profit(key, margin, cost)
            lo, hi = percentile_ci(draws) if key != "no_email" else (0.0, 0.0)
            dlo, dhi = percentile_ci(draws - ref_draws)
            rows.append(dict(policy=key, label=p["label"], share_emailed=self.share_emailed(key),
                             incremental_spend=1000 * self._combine(self.point, p["rule"]), profit=point, lo=lo, hi=hi,
                             vs_reference=point - ref_point, vs_lo=dlo, vs_hi=dhi))
        return pd.DataFrame(rows)

    def break_even_cost(self, key, margin):
        """Highest cost per send at which the policy's point estimate still breaks even."""
        sent = self.share_emailed(key)
        return margin * self._combine(self.point, POLICIES[key]["rule"]) / sent if sent else float("nan")

    def grid(self, margins=c.MARGIN_GRID, costs=c.COST_GRID):
        """Every policy at every margin and cost, plus which one has the highest point estimate."""
        out = pd.concat([self.table(m, k).assign(margin=m, cost=k) for m in margins for k in costs], ignore_index=True)
        out["best"] = out.groupby(["margin", "cost"]).profit.transform("max") == out.profit
        return out
