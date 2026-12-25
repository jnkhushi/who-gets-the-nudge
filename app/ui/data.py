"""Reads the published results and applies the visitor's assumptions through the project's own policy code."""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from nudge import config as c  # noqa: E402
from nudge.policy import PolicyValue  # noqa: E402
from nudge.stats import percentile_ci  # noqa: E402

HELD_OUT, EVERYONE = "Held-out half", "All 64,000"
SEGMENTS = {
    "affinity": {"womens_only": "Bought women's only", "mens_only": "Bought men's only", "both": "Bought both"},
    "customer_type": {"New": "New customers", "Established": "Established customers"},
}
BREAK_EVEN_SPEND = c.BASE_COST / c.BASE_MARGIN


def _stamp(path):
    """Changes whenever the file does. Used as a cache key, so a running server never serves old results."""
    s = path.stat()
    return str(path), s.st_mtime_ns, s.st_size


@st.cache_data(max_entries=2)
def _results(stamp):
    return json.loads(c.RESULTS_JSON.read_text(encoding="utf-8"))


def results():
    return _results(_stamp(c.RESULTS_JSON))


def require_results():
    """Stop with a useful message when the published outputs are missing or unreadable."""
    try:
        r = results()
        missing = {"effects", "arms", "confirm", "policy_b", "policy_all", "lift_gap", "lead_power", "next_test"} - set(r)
        if missing or not c.CELLS_CSV.exists():
            raise ValueError
    except (OSError, ValueError):
        st.error("The published results could not be read. Run `python src/run_analysis.py` to create the files in "
                 "`reports/`, then reload this page.")
        st.stop()
    return r


def effect(metric, arm):
    return next(e for e in results()["effects"] if e["metric"] == metric and e["arm"] == arm)


def published_policies(sample):
    """Policy results at the base margin and cost, exactly as published."""
    return {p["policy"]: p for p in results()["policy_b" if sample == HELD_OUT else "policy_all"]}


@st.cache_resource(show_spinner="Resampling customers for the intervals…", max_entries=2)
def _policy_value(sample, stamp):
    cells = pd.read_csv(c.CELLS_CSV)
    return PolicyValue(cells[cells.half == "B"] if sample == HELD_OUT else cells)


@st.cache_data(show_spinner=False, max_entries=500)
def _scenario(sample, margin, cost, stamp):
    return _policy_value(sample, stamp).table(margin, cost)


def scenario(sample, margin, cost):
    return _scenario(sample, margin, cost, _stamp(c.CELLS_CSV))


@st.cache_data(show_spinner=False, max_entries=5000)
def _profit_interval(sample, policy, margin, cost, stamp):
    point, draws = _policy_value(sample, stamp).profit(policy, margin, cost)
    return (point, *percentile_ci(draws))


def profit_interval(sample, policy, margin, cost):
    """(estimate, low, high) of profit per 1,000 customers."""
    return _profit_interval(sample, policy, margin, cost, _stamp(c.CELLS_CSV))


def segment_rows(segment, metric, arms, held_out):
    """Published effects per customer group. The exploration half has no published intervals."""
    r, rows = results(), []
    for level, label in SEGMENTS[segment].items():
        for i, arm in enumerate(arms):
            if held_out:
                x = next(e for e in r["segment_effects_b"]
                         if (e["segment"], e["level"], e["metric"], e["arm"]) == (segment, level, metric, arm))
                got = dict(value=x["diff"], lo=x["lo"], hi=x["hi"], n=x["n_treat"], n_control=x["n_control"])
            else:
                x = next(e for e in r["segments"]
                         if (e["half"], e["segment_name"], e["level"], e["arm"]) == ("A", segment, level, arm))
                got = dict(value=x[f"{metric}_diff"], lo=None, hi=None, n=x["customers"], n_control=x["control_customers"])
            rows.append(dict(got, label=label, arm=arm, first=i == 0))
    return rows
