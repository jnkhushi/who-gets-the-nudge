"""The app loads, and its controls change its answers."""
import pytest
from streamlit.testing.v1 import AppTest

from nudge.config import ROOT

ROUTER = str(ROOT / "app" / "streamlit_app.py")


def page(name):
    at = AppTest.from_file(str(ROOT / "app" / f"{name}.py"), default_timeout=60).run()
    assert not at.exception
    return at


def test_router_loads_the_readout():
    at = AppTest.from_file(ROUTER, default_timeout=60).run()
    assert not at.exception
    assert "Which customers" in at.title[0].value


def test_readout_reports_srm_and_all_six_tests(results):
    at = page("readout")
    assert f"p = {results['srm']['p']:.2f}" in [m.value for m in at.metric]
    assert len(at.dataframe[0].value) == 6


def test_simulator_reacts_to_cost():
    at = page("simulator")
    cheap = at.dataframe[0].value["Profit per 1,000"].tolist()
    at.slider(key="cost").set_value(1.0).run()
    assert not at.exception
    assert at.dataframe[0].value["Profit per 1,000"].tolist() != cheap
    assert "Send nothing" in at.warning[0].value


def test_simulator_reacts_to_sample():
    at = page("simulator")
    assert at.dataframe[0].value.set_index("Policy").loc["Men's email to everyone", "Verdict"] == "Uncertain"
    at.radio(key="sample").set_value("All 64,000").run()
    assert at.dataframe[0].value.set_index("Policy").loc["Men's email to everyone", "Verdict"] == "Profitable"


@pytest.mark.parametrize("metric,slider,value", [("Spend per customer", "mde_spend", 1.0), ("Visit rate", "mde_visit", 2.0)])
def test_power_page_needs_fewer_customers_for_bigger_effects(metric, slider, value):
    at = page("power_page")
    at.radio(key="metric").set_value(metric).run()
    before = int(at.metric[0].value.replace(",", ""))
    at.slider(key=slider).set_value(value).run()
    assert not at.exception
    assert int(at.metric[0].value.replace(",", "")) == pytest.approx(before / 4, rel=0.08)


@pytest.mark.parametrize("name", ["readout", "simulator", "power_page"])
def test_no_unescaped_dollar_pairs(name):
    """Two bare dollar signs in one text block render as a formula and garble the sentence."""
    at = page(name)
    blocks = [*at.markdown, *at.caption, *at.success, *at.info, *at.warning]
    assert blocks
    for b in blocks:
        assert b.value.replace("\\$", "").count("$") < 2, b.value
