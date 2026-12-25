"""Who Should Get the Nudge: experiment workspace. Run: streamlit run app/streamlit_app.py"""
import streamlit as st

from ui import theme
from ui.data import require_results

st.set_page_config(page_title="Who Should Get the Nudge", page_icon=":material/experiment:", layout="wide")
theme.current()
for name in list(st.session_state):  # keep choices when the visitor changes page
    if name.startswith("pick_") or name == "theme":
        st.session_state[name] = st.session_state[name]
theme.apply()
results = require_results()

pages = [
    st.Page("views/overview.py", title="Overview", icon=":material/overview:", default=True),
    st.Page("views/analysis.py", title="Experiment analysis", icon=":material/lab_profile:"),
    st.Page("views/customers.py", title="Customer insights", icon=":material/group:"),
    st.Page("views/targeting.py", title="Targeting strategy", icon=":material/alt_route:"),
    st.Page("views/decision.py", title="Decision workspace", icon=":material/fact_check:"),
]
here = st.navigation(pages, position="hidden")
CREDIT = ('<div class="railfoot">Khushi Jain<br><a href="https://github.com/jnkhushi/who-gets-the-nudge" target="_blank">'
          "Code and methods on GitHub</a></div>")
with st.sidebar:
    st.html('<div class="brand">Who Should Get the Nudge<small>Email experiment, 2008</small></div>')
    for p in pages:
        with st.container(key="nav_current" if p.title == here.title else f"nav_{p.title.split()[0].lower()}"):
            st.page_link(p)
    st.html(CREDIT)

# Phones: a labelled menu replaces the sidebar (style.css shows one or the other). A new key per page makes it open on that page.
with st.container(key="phone_nav"):
    titles = [p.title for p in pages]  # compare names: page objects are new on every run
    chosen = st.selectbox("Go to page", titles, index=titles.index(here.title), key=f"goto_{here.title}")
if chosen != here.title:
    st.switch_page(pages[titles.index(chosen)])

with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
    st.html(f'<div class="context"><b>Men\'s and women\'s email test</b><span>Completed</span><span>{results["n"]:,} customers</span></div>')
    st.radio("Theme", ["Light", "Dark"], key="theme", horizontal=True, label_visibility="collapsed", width="content")
here.run()
with st.container(key="phone_credit"):
    st.html(CREDIT)
