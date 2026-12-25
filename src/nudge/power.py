"""Sample size and power for comparing two means or two rates with equal arms, two-sided."""
import math

import numpy as np
from scipy import stats


def _z(alpha, power):
    return stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)


def n_per_arm_means(sd1, sd2, mde, alpha=0.05, power=0.80):
    """Customers per arm to detect a difference in means of `mde` (same unit as the SDs)."""
    if mde == 0:
        raise ValueError("The difference to detect must not be zero.")
    return math.ceil(_z(alpha, power) ** 2 * (sd1**2 + sd2**2) / mde**2)


def n_per_arm_rates(baseline, mde, alpha=0.05, power=0.80):
    """Customers per arm to detect an absolute change of `mde` in a rate."""
    p2 = baseline + mde
    if not 0 < p2 < 1 or mde == 0:
        raise ValueError("Baseline plus the change must stay between 0 and 1, and the change must not be zero.")
    return math.ceil(_z(alpha, power) ** 2 * (baseline * (1 - baseline) + p2 * (1 - p2)) / mde**2)


def mde_means(sd1, sd2, n_per_arm, alpha=0.05, power=0.80):
    """Smallest difference in means detectable with n customers per arm."""
    return _z(alpha, power) * math.sqrt((sd1**2 + sd2**2) / n_per_arm)


def power_for(true_diff, se, alpha=0.05):
    """Chance that a two-sided z-test is significant when the true difference is `true_diff`."""
    z = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.sf(z - true_diff / se) + stats.norm.cdf(-z - true_diff / se))


def simulated_power(base, new, true_diff, n_per_arm, rng, draws=20_000):
    """Power by simulation when the gain comes from more buyers rather than bigger orders.

    `base` and `new` are observed spend per customer. The share of buyers in `new` is scaled so that its mean is
    the mean of `base` plus `true_diff`. More buyers also means more spread, which the closed formula ignores.
    """
    scale = (np.mean(base) + true_diff) / np.mean(new)
    arms = []
    for x, k in ((new, scale), (base, 1)):
        values, counts = np.unique(np.asarray(x, float), return_counts=True)
        p = counts / counts.sum() * np.where(values > 0, k, 1)
        p[values == 0] = 1 - p[values > 0].sum()
        drawn = np.concatenate([rng.multinomial(n_per_arm, p, size=1000) for _ in range(draws // 1000)])
        mean = drawn @ values / n_per_arm
        arms.append((mean, (drawn @ values**2 / n_per_arm - mean**2) / n_per_arm))
    (m1, v1), (m0, v0) = arms
    return float(np.mean(np.abs(m1 - m0) / np.sqrt(v1 + v0) > stats.norm.ppf(0.975)))
