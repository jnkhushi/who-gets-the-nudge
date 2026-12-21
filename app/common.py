"""Shared loading and chart helpers for the app."""
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nudge import config as c  # noqa: E402
from nudge.policy import PolicyValue  # noqa: E402

COLOR = {"Men's email": "#257de0", "Women's email": "#f47230"}


@st.cache_data
def results():
    return json.loads(c.RESULTS_JSON.read_text(encoding="utf-8"))


@st.cache_resource(show_spinner="Resampling customers…")
def policy_value(half_b_only):
    cells = pd.read_csv(c.CELLS_CSV)
    return PolicyValue(cells[cells.half == "B"] if half_b_only else cells)


def dollars(v, digits=0):
    return f"{'−' if v < 0 else ''}${abs(v):,.{digits}f}"


def md(text):
    """Escape dollar signs: Streamlit reads a pair of them as a formula."""
    return text.replace("$", "\\$")


def p_text(p):
    return "<0.0001" if p < 0.0001 else f"{p:.4f}"


def interval_chart(df, y, x_title, fmt, color=None, height=170, sort=None):
    """Point estimate with a 95% interval and a dashed line at zero. Needs columns diff, lo, hi."""
    tip = [alt.Tooltip(y, title=" "), alt.Tooltip("diff", title="Estimate", format=fmt),
           alt.Tooltip("lo", title="95% low", format=fmt), alt.Tooltip("hi", title="95% high", format=fmt)]
    base = alt.Chart(df).encode(y=alt.Y(y, title=None, sort=sort, axis=alt.Axis(labelLimit=320)), tooltip=tip)
    col = (alt.Color(color, scale=alt.Scale(domain=list(COLOR), range=list(COLOR.values())), legend=None)
           if color else alt.value("#257de0"))
    bars = base.mark_rule(strokeWidth=3).encode(x=alt.X("lo", title=x_title), x2="hi", color=col)
    dots = base.mark_point(filled=True, size=130, opacity=1, stroke="white", strokeWidth=1.5).encode(x="diff", color=col)
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(strokeDash=[6, 4], color="#666666", strokeWidth=1.5).encode(x="x")
    return (zero + bars + dots).properties(height=height)
