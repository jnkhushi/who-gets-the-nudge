"""Sample size for comparing two means or two rates with equal arms, two-sided."""
import math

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
