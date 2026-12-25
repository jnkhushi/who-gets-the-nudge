"""Effect estimates, intervals and tests. Small functions so each can be checked by hand."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from . import config as c


def srm_test(counts, expected_share=None):
    """Chi-square goodness of fit of arm sizes against the planned split."""
    counts = np.asarray(counts, float)
    share = np.full(len(counts), 1 / len(counts)) if expected_share is None else np.asarray(expected_share)
    chi2, p = stats.chisquare(counts, counts.sum() * share)
    return float(chi2), float(p)


def smd(x, y):
    """Standardised mean difference, pooled SD as the scale."""
    sd = np.sqrt((np.var(x, ddof=1) + np.var(y, ddof=1)) / 2)
    return float((np.mean(x) - np.mean(y)) / sd) if sd > 0 else 0.0


def balance_table(df):
    """SMD of every pre-treatment level, each email arm against control."""
    x = pd.concat(
        [df[["recency", "history", "mens", "womens", "newbie"]],
         pd.get_dummies(df[["zip_code", "channel", "history_segment"]], dtype=float)], axis=1)
    ctrl = (df.arm == c.CONTROL).to_numpy()
    rows = []
    for col in x:
        v = x[col].to_numpy(float)
        rows.append({"covariate": col, "control_mean": v[ctrl].mean(),
                     **{f"{a}_mean": v[(df.arm == a).to_numpy()].mean() for a in c.EMAILS},
                     **{f"{a}_smd": smd(v[(df.arm == a).to_numpy()], v[ctrl]) for a in c.EMAILS}})
    return pd.DataFrame(rows)


def omnibus_balance(df):
    """Likelihood-ratio test: do the pre-treatment columns jointly predict the arm?"""
    d = df.assign(arm_code=df.arm.map({"none": 0, "mens": 1, "womens": 2}))
    m = smf.mnlogit("arm_code ~ recency + np.log(history) + mens + womens + newbie "
                    "+ C(zip_code) + C(channel)", d).fit(disp=0)
    return {"lr": float(m.llr), "df": int(m.df_model), "p": float(m.llr_pvalue)}


def welch(t, k, alpha=c.ALPHA):
    """Difference in means with Welch's unequal-variance t interval."""
    t, k = np.asarray(t, float), np.asarray(k, float)
    vt, vk = t.var(ddof=1) / len(t), k.var(ddof=1) / len(k)
    diff, se = t.mean() - k.mean(), np.sqrt(vt + vk)
    dof = (vt + vk) ** 2 / (vt**2 / (len(t) - 1) + vk**2 / (len(k) - 1))
    half = stats.t.ppf(1 - alpha / 2, dof) * se
    return dict(diff=float(diff), se=float(se), lo=float(diff - half), hi=float(diff + half),
                p=float(2 * stats.t.sf(abs(diff / se), dof)))


def two_proportions(t, k, alpha=c.ALPHA):
    """Pooled z-test for the p-value, unpooled Wald interval for the difference."""
    t, k = np.asarray(t, float), np.asarray(k, float)
    pt, pk, nt, nk = t.mean(), k.mean(), len(t), len(k)
    pool = (t.sum() + k.sum()) / (nt + nk)
    z = (pt - pk) / np.sqrt(pool * (1 - pool) * (1 / nt + 1 / nk))
    se = np.sqrt(pt * (1 - pt) / nt + pk * (1 - pk) / nk)
    half = stats.norm.ppf(1 - alpha / 2) * se
    return dict(diff=float(pt - pk), se=float(se), lo=float(pt - pk - half), hi=float(pt - pk + half),
                p=float(2 * stats.norm.sf(abs(z))))


def boot_means(x, n_boot, rng):
    """Bootstrap means of x.

    Drawing n customers with replacement is the same as drawing multinomial counts over the
    distinct values, which is far cheaper when 99% of spend values are zero.
    """
    values, counts = np.unique(np.asarray(x, float), return_counts=True)
    n = counts.sum()
    out = np.empty(n_boot)
    for s in range(0, n_boot, 1000):
        k = min(1000, n_boot - s)
        out[s:s + k] = rng.multinomial(n, counts / n, size=k) @ values / n
    return out


def percentile_ci(draws, alpha=c.ALPHA):
    lo, hi = np.quantile(draws, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def holm(pvalues):
    """Holm step-down adjusted p-values, in the original order."""
    p = np.asarray(pvalues, float)
    order, m = np.argsort(p), len(p)
    stepped = np.maximum.accumulate((m - np.arange(m)) * p[order])
    out = np.empty(m)
    out[order] = np.minimum(stepped, 1)
    return out


def effect_table(df, n_boot=c.N_BOOT, seed=c.SEED):
    """The pre-planned family of six tests, Holm-adjusted together."""
    rng = np.random.default_rng(seed)
    rows = []
    for metric in c.METRICS:
        k = df.loc[df.arm == c.CONTROL, metric].to_numpy(float)
        for arm in c.EMAILS:
            t = df.loc[df.arm == arm, metric].to_numpy(float)
            r = welch(t, k) if metric == "spend" else two_proportions(t, k)
            r.update(metric=metric, arm=arm, n_treat=len(t), n_control=len(k),
                     mean_treat=t.mean(), mean_control=k.mean(), rel_lift=t.mean() / k.mean() - 1,
                     test="Welch t" if metric == "spend" else "Two-proportion z")
            draws_t, draws_k = boot_means(t, n_boot, rng), boot_means(k, n_boot, rng)
            r["boot_lo"], r["boot_hi"] = percentile_ci(draws_t - draws_k)
            r["rel_lo"], r["rel_hi"] = percentile_ci(draws_t / draws_k - 1)
            rows.append(r)
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p)
    return out


def lift_gap(df, n_boot=c.N_BOOT, seed=c.SEED):
    """H2: percentage lift in spend minus percentage lift in visits, for each email.

    Both lifts come from the same customers, so each draw resamples customers and recomputes the two together.
    Comparing the two separate intervals by eye would ignore that link.
    """
    rng = np.random.default_rng(seed)
    point, draws = {}, {}
    for arm in c.ARMS:
        cell = df[df.arm == arm].groupby(["visit", "spend"]).size().reset_index(name="customers")
        values, counts = cell[["visit", "spend"]].to_numpy(float), cell.customers.to_numpy()
        n = counts.sum()
        point[arm] = counts @ values / n
        draws[arm] = np.concatenate([rng.multinomial(n, counts / n, size=1000) @ values / n for _ in range(n_boot // 1000)])
    rows = []
    for arm in c.EMAILS:
        visit, spend = point[arm] / point[c.CONTROL] - 1
        ratio = draws[arm] / draws[c.CONTROL]
        lo, hi = percentile_ci(ratio[:, 1] - ratio[:, 0])
        rows.append(dict(arm=arm, visit_lift=float(visit), spend_lift=float(spend), gap=float(spend - visit), lo=lo, hi=hi))
    return pd.DataFrame(rows)


def cuped(y, x):
    """CUPED: subtract the part of y that pre-treatment x predicts. Theta is pooled over arms."""
    y = np.asarray(y, float)
    x = np.asarray(x, float).reshape(len(y), -1)
    xc = x - x.mean(axis=0)
    theta, *_ = np.linalg.lstsq(xc, y - y.mean(), rcond=None)
    return y - xc @ theta, theta


def covariates(df):
    """All pre-treatment columns as numbers, reference levels dropped."""
    return pd.concat(
        [df[["history", "recency", "mens", "womens", "newbie"]].astype(float),
         pd.get_dummies(df[["zip_code", "channel", "history_segment"]], drop_first=True, dtype=float)], axis=1)


def cuped_table(df):
    versions = {"History only": df[["history"]], "All pre-treatment": covariates(df)}
    rows = []
    for metric in c.METRICS:
        y = df[metric].to_numpy(float)
        for arm in c.EMAILS:
            t, k = (df.arm == arm).to_numpy(), (df.arm == c.CONTROL).to_numpy()
            raw = welch(y[t], y[k])
            for name, x in versions.items():
                adj = welch(*(lambda a: (a[t], a[k]))(cuped(y, x)[0]))
                rows.append(dict(metric=metric, arm=arm, version=name, raw_diff=raw["diff"], raw_lo=raw["lo"],
                                 raw_hi=raw["hi"], adj_diff=adj["diff"], adj_lo=adj["lo"], adj_hi=adj["hi"],
                                 variance_reduction=1 - adj["se"] ** 2 / raw["se"] ** 2,
                                 ci_width_change=(adj["hi"] - adj["lo"]) / (raw["hi"] - raw["lo"]) - 1))
    return pd.DataFrame(rows)


def interaction(df, metric, arm, segment_col, level, reference=None, compare="none"):
    """Is the effect of `arm` (against `compare`) different for `level`? OLS with HC1 errors.

    The interaction coefficient is: effect among `level` minus effect among everyone else
    (or among `reference` only, when given).
    """
    d = df[df.arm.isin([arm, compare])]
    if reference is not None:
        d = d[d[segment_col].isin([level, reference])]
    d = d.assign(t=(d.arm == arm).astype(int), s=(d[segment_col] == level).astype(int))
    m = smf.ols(f"{metric} ~ t * s", d).fit(cov_type="HC1")
    lo, hi = m.conf_int().loc["t:s"]
    return dict(diff=float(m.params["t:s"]), lo=float(lo), hi=float(hi), p=float(m.pvalues["t:s"]), n=int(len(d)))


def segment_effects(df, columns):
    """Effect of each email within each level of each column, with 95% intervals."""
    rows = []
    for col in columns:
        for level, g in df.groupby(col):
            for metric in ("spend", "visit"):
                k = g.loc[g.arm == c.CONTROL, metric]
                for arm in c.EMAILS:
                    t = g.loc[g.arm == arm, metric]
                    r = (welch if metric == "spend" else two_proportions)(t, k)
                    rows.append(dict(segment=col, level=level, metric=metric, arm=arm, n_treat=len(t),
                                     n_control=len(k), mean_control=float(k.mean()), **r))
    return pd.DataFrame(rows)
