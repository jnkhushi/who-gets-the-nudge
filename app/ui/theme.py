"""Colour tokens for the two themes, and the switch between them."""
from pathlib import Path

import streamlit as st

TOKENS = {
    "Dark": dict(bg="#0f1312", panel="#161b1a", raise_="#1f2625", line="#29312f", line2="#3b4643", ink="#eaeeec",
                 ink2="#aab4b0", ink3="#84908b", mens="#4c8dff", womens="#e0752d", none="#84908b", grid="#222a28"),
    "Light": dict(bg="#f4f6f4", panel="#ffffff", raise_="#e9edea", line="#dbe0dd", line2="#b9c2bd", ink="#16201c",
                  ink2="#4d5b55", ink3="#66736d", mens="#2a78d6", womens="#d95926", none="#74817b", grid="#e2e7e4"),
}
POLICY_TOKEN = {"mens_all": "mens", "womens_all": "womens", "no_email": "none", "selective": "ink3", "matched": "ink"}
_CSS = Path(__file__).with_name("style.css")


def current():
    if "theme" not in st.session_state:
        st.session_state["theme"] = "Light" if st.query_params.get("theme", "").lower() == "light" else "Dark"
    return st.session_state["theme"]


def token(name):
    return TOKENS[current()][name]


def apply():
    names = "".join(f"--{k.rstrip('_')}:{v};" for k, v in TOKENS[current()].items())
    scheme = current().lower()
    st.html(f"<style>:root{{{names}color-scheme:{scheme}}}{_CSS.read_text(encoding='utf-8')}</style>")
