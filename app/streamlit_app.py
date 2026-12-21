"""Who Should Get the Nudge: interactive experiment readout. Run: streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Who Should Get the Nudge", layout="wide")
st.navigation([
    st.Page("readout.py", title="Experiment readout", default=True),
    st.Page("simulator.py", title="Targeting simulator"),
    st.Page("power_page.py", title="Power calculator"),
]).run()
