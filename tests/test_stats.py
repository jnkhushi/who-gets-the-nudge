"""Statistical functions against closed forms, reference libraries and simulation."""
import numpy as np
import pytest
from scipy import stats as sps
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportions_ztest

from nudge import power, stats


def test_srm_flags_a_broken_split_and_passes_a_fair_one():
    assert stats.srm_test([1000, 1000, 1000])[1] == pytest.approx(1)
    assert stats.srm_test([21000, 21000, 22000])[1] < 0.001


def test_welch_matches_scipy():
    rng = np.random.default_rng(1)
    a, b = rng.normal(1, 3, 400), rng.normal(0, 1, 900)
    r, ref = stats.welch(a, b), sps.ttest_ind(a, b, equal_var=False)
    ci = ref.confidence_interval()
    assert (r["p"], r["lo"], r["hi"]) == pytest.approx((ref.pvalue, ci.low, ci.high))


def test_two_proportions_matches_statsmodels():
    a, b = np.r_[np.ones(60), np.zeros(440)], np.r_[np.ones(40), np.zeros(560)]
    assert stats.two_proportions(a, b)["p"] == pytest.approx(proportions_ztest([60, 40], [500, 600])[1])


def test_holm_matches_statsmodels_and_never_lowers_a_p_value():
    p = [0.04, 0.001, 0.03, 0.2, 0.0004, 0.6]
    out = stats.holm(p)
    assert out == pytest.approx(multipletests(p, method="holm")[1])
    assert (out >= np.array(p)).all()


def test_multinomial_bootstrap_matches_row_resampling():
    rng = np.random.default_rng(2)
    x = np.where(rng.random(2000) < 0.02, rng.exponential(100, 2000).round(), 0)
    fast = stats.boot_means(x, 4000, np.random.default_rng(3))
    slow = np.array([rng.choice(x, len(x)).mean() for _ in range(4000)])
    assert fast.mean() == pytest.approx(x.mean(), rel=0.03)
    assert fast.std() == pytest.approx(slow.std(), rel=0.06)


def test_welch_interval_covers_the_truth_about_95_percent_of_the_time():
    rng = np.random.default_rng(4)
    hits = 0
    for _ in range(1500):
        r = stats.welch(rng.normal(0.5, 2, 150), rng.normal(0, 1, 100))
        hits += r["lo"] <= 0.5 <= r["hi"]
    assert 0.93 < hits / 1500 < 0.97


def test_cuped_is_unbiased_and_cuts_variance_by_r_squared():
    rng = np.random.default_rng(5)
    n, gaps = 1500, []
    for _ in range(300):
        x = rng.normal(size=n)
        t = rng.permutation(np.r_[np.ones(n // 2), np.zeros(n // 2)]).astype(bool)
        y = 0.3 * t + 0.8 * x + rng.normal(0, 0.6, n)
        adj, _ = stats.cuped(y, x)
        gaps.append((adj[t].mean() - adj[~t].mean(), adj.var() / y.var()))
    est, ratio = np.mean(gaps, axis=0)
    assert est == pytest.approx(0.3, abs=0.01)
    assert ratio == pytest.approx(1 - 0.64, abs=0.04)  # correlation 0.8 -> 64% removed


def test_cuped_covariates_are_all_pre_treatment(df):
    cols = " ".join(stats.covariates(df).columns)
    assert not any(bad in cols for bad in ("visit", "conversion", "spend", "arm"))
    assert "history" in cols


def test_power_matches_statsmodels_and_simulation():
    n = power.n_per_arm_means(2, 2, 0.5)
    assert n == pytest.approx(NormalIndPower().solve_power(0.25, alpha=0.05, power=0.8), abs=1)
    assert power.mde_means(2, 2, n) == pytest.approx(0.5, abs=0.002)
    rng = np.random.default_rng(6)
    r = power.n_per_arm_rates(0.10, 0.03)
    a, b = rng.binomial(r, 0.13, 6000) / r, rng.binomial(r, 0.10, 6000) / r
    z = (a - b) / np.sqrt(a * (1 - a) / r + b * (1 - b) / r)
    assert np.mean(abs(z) > 1.96) == pytest.approx(0.80, abs=0.02)


def test_power_rejects_impossible_inputs():
    for call in (lambda: power.n_per_arm_means(1, 1, 0), lambda: power.n_per_arm_rates(0.99, 0.02)):
        with pytest.raises(ValueError):
            call()
