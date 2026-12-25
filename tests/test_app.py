"""The app loads, shows the published numbers, never oversells targeting, and its controls change its answers."""
import json
import re
from html import unescape
from itertools import product

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from nudge.config import ROOT
from ui.format import lift, money, money0, p_value, percent, points, span

VIEWS = ["overview", "analysis", "customers", "targeting", "decision"]


def page(name):
    at = AppTest.from_file(str(ROOT / "app" / "views" / f"{name}.py"), default_timeout=60).run()
    assert not at.exception
    return at


def html(at):
    return " ".join(x.proto.body for x in at.get("html") if not x.proto.body.startswith("<style>"))


def text(at):
    """Everything a visitor reads on the page, as one line."""
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html(at))))


def pick(at, key, value):
    widget = next(w for kind in (at.radio, at.slider, at.selectbox) for w in kind if w.key == key)
    widget.set_value(value).run()
    assert not at.exception
    return at


def test_router_opens_on_the_recommendation():
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()
    assert not at.exception
    assert "Send the men's email to everyone, if a send costs less than about $0.19" in text(at)


def test_theme_switch_changes_the_colours():
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()
    style = lambda: next(x.proto.body for x in at.get("html") if x.proto.body.startswith("<style>"))
    assert "--bg:#0f1312" in style()
    pick(at, "theme", "Light")
    assert "--bg:#f4f6f4" in style()


TITLES = ["Overview", "Experiment analysis", "Customer insights", "Targeting strategy", "Decision workspace"]


@pytest.mark.parametrize("title", TITLES[1:])
def test_phone_menu_is_labelled_and_opens_the_chosen_page(title):
    """AppTest forgets the current page between runs, so each page is opened from a fresh start."""
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()
    menu = lambda: next(w for w in at.selectbox if w.key.startswith("goto_"))
    assert (menu().label, menu().options, menu().value) == ("Go to page", TITLES, "Overview")
    menu().set_value(title).run()
    assert not at.exception
    assert menu().value == title and menu().key == f"goto_{title}"
    assert f'<h1 class="t1">{title}</h1>' in html(at)


def test_overview_shows_published_group_results(results):
    seen = text(page("overview"))
    for a in results["arms"]:
        for part in (f"{a['customers']:,}", percent(a["visit_rate"]), percent(a["conversion_rate"], 2), money(a["spend_per_customer"]), money(a["spend_per_buyer"])):
            assert part in seen
    assert f"p = {results['srm']['p']:.2f}" in seen


def test_overview_headline_claim_follows_from_the_intervals(results):
    """'Only the men's clearly pays for itself' needs men's above and women's across the break-even spend."""
    from ui.data import BREAK_EVEN_SPEND
    spend = {e["arm"]: e for e in results["effects"] if e["metric"] == "spend"}
    assert spend["mens"]["lo"] > BREAK_EVEN_SPEND
    assert 0 < spend["womens"]["lo"] < BREAK_EVEN_SPEND < spend["womens"]["hi"]


def test_analysis_shows_all_six_tests(results):
    seen = text(page("analysis"))
    for e in results["effects"]:
        fmt = money if e["metric"] == "spend" else lambda v: points(v, 2)
        for part in (fmt(e["diff"]), span(e["lo"], e["hi"], fmt), lift(e["rel_lift"]), unescape(p_value(e["p_holm"]))):
            assert part in seen


@pytest.mark.parametrize("outcome,metric", [("Spend", "spend"), ("Visits", "visit"), ("Conversion", "conversion")])
def test_analysis_percentage_view(results, outcome, metric):
    at = pick(pick(page("analysis"), "pick_metric", outcome), "pick_scale", "Percentage lift")
    for e in (x for x in results["effects"] if x["metric"] == metric):
        assert span(e["rel_lo"], e["rel_hi"], lift) in text(at)


@pytest.mark.parametrize("group,segment", [("Past purchases", "affinity"), ("New or established", "customer_type")])
@pytest.mark.parametrize("outcome,metric,fmt", [("Visits", "visit", points), ("Spend", "spend", money)])
def test_customer_filters_show_published_segment_results(results, group, segment, outcome, metric, fmt):
    at = pick(pick(page("customers"), "pick_segment", group), "pick_outcome", outcome)
    for x in results["segment_effects_b"]:
        if (x["segment"], x["metric"]) == (segment, metric):
            assert span(x["lo"], x["hi"], fmt) in text(at)
    pick(at, "pick_half", "Exploration half")
    seen = text(at)
    assert "Exploratory data" in seen and "Not published" in seen
    for x in results["segments"]:
        if (x["half"], x["segment_name"]) == ("A", segment):
            assert fmt(x[f"{metric}_diff"]) in seen


@pytest.mark.parametrize("sample,key", [("Held-out half", "policy_b"), ("All 64,000", "policy_all")])
def test_targeting_opens_on_the_published_policy_results(results, sample, key):
    at = pick(page("targeting"), "pick_sample", sample)
    seen = text(at)
    assert "Published assumptions" in seen
    for p in results[key]:
        assert money0(p["profit"]) in seen and span(p["lo"], p["hi"], money0) in seen
        if p["policy"] != "mens_all":
            assert span(p["vs_lo"], p["vs_hi"], money0) in seen


def test_targeting_reacts_to_cost_and_says_when_everything_loses():
    at = page("targeting")
    pick(at, "pick_cost", 1.0)
    assert "every email policy is estimated to lose money" in text(at)
    assert "Your scenario" in text(at)


def test_targeting_is_never_presented_as_proven():
    """No success banner anywhere, and no scenario may call a lead 'shown' while its interval includes zero."""
    from ui.data import EVERYONE, HELD_OUT, scenario
    at = page("targeting")
    assert "a lead over the men's email to everyone is not shown" in text(at)
    for name in VIEWS:
        assert not page(name).success
    for sample, margin, cost in product((HELD_OUT, EVERYONE), (.1, .4, .6), (.01, .1, .5)):
        matched = scenario(sample, margin, cost).set_index("policy").loc["matched"]
        assert matched.vs_lo <= 0


def test_limits_of_the_targeting_result_are_on_the_page(results):
    held, nxt = results["lead_power"]["held_out"], results["next_test"]
    seen = text(page("targeting"))
    for part in ("Not shown does not mean no gain", f"about {money0(held['detectable'])}", f"only {held['power_at_held_out_lead']:.0%} of the time",
                 "chose the men's email for every group"):
        assert part in seen
    seen = text(page("decision"))
    for part in ("chose the men's email for every group", f"about {nxt['power_at_held_out_gap']:.0%} of the time", "is not a forecast",
                 "would not prove that targeting has no value", f"{round(nxt['n_for_held_out_gap'], -2):,}"):
        assert part in seen


@pytest.mark.parametrize("outcome", ["Spend", "Visits"])
def test_percentage_view_does_not_claim_spend_grew_faster(outcome):
    seen = text(pick(pick(page("analysis"), "pick_metric", outcome), "pick_scale", "Percentage lift"))
    assert "The data can't say" in seen and "both 95% intervals include zero" in seen
    assert "46 points (−7 to 121)" in seen


def test_decision_shows_the_rule_on_both_samples(results):
    seen = text(page("decision"))
    for key in ("policy_b", "policy_all"):
        p = {x["policy"]: x for x in results[key]}
        for part in (span(p["mens_all"]["lo"], p["mens_all"]["hi"], money0), span(p["matched"]["lo"], p["matched"]["hi"], money0),
                     span(p["matched"]["vs_lo"], p["matched"]["vs_hi"], money0)):
            assert part in seen
    assert "judgement call" in seen and "13,107" in seen


@pytest.mark.parametrize("metric,slider,value", [("Spend per customer", "pick_mde_spend", 1.0), ("Visit rate", "pick_mde_visit", 2.0)])
def test_planner_needs_fewer_customers_for_bigger_effects(metric, slider, value):
    size = lambda at: int(re.search(r"([\d,]+) customers in each of two groups", text(at))[1].replace(",", ""))
    at = pick(page("decision"), "pick_test_metric", metric)
    before = size(at)
    pick(at, slider, value)
    assert size(at) == pytest.approx(before / 4, rel=0.08)
    pick(at, "pick_power", "95%")
    pick(at, "pick_alpha", "1%")
    pick(at, "pick_now", "No email")
    pick(at, "pick_who", "All customers")


@pytest.mark.parametrize("name", VIEWS)
def test_every_choice_on_every_page_works(name):
    at = page(name)
    for key, options in [(w.key, list(w.options)) for w in at.radio]:
        for o in options:
            pick(at, key, o)
            assert not re.search(r"\b(nan|None|inf)\b", text(at))


def test_replaced_result_files_are_read_without_a_restart(monkeypatch, tmp_path, results):
    """A deployment swaps the files under a running server; old cached values must not survive it."""
    from nudge import config
    from ui import data
    out, cells = tmp_path / "results.json", tmp_path / "cells.csv"
    out.write_text(json.dumps(results), encoding="utf-8")
    table = pd.read_csv(config.CELLS_CSV)
    table.to_csv(cells, index=False)
    monkeypatch.setattr(config, "RESULTS_JSON", out)
    monkeypatch.setattr(config, "CELLS_CSV", cells)
    assert data.results()["n"] == results["n"]
    before = data.scenario(data.EVERYONE, .4, .1), data.profit_interval(data.EVERYONE, "mens_all", .4, .1)
    assert data.profit_interval(data.EVERYONE, "mens_all", .4, .1) == before[1]

    out.write_text(json.dumps(dict(results, n=results["n"] + 1)), encoding="utf-8")
    table[table.arm == "none"].assign(spend=0.0).pipe(lambda z: pd.concat([table[table.arm != "none"], z])).to_csv(cells, index=False)
    assert data.results()["n"] == results["n"] + 1
    assert data.scenario(data.EVERYONE, .4, .1).profit[0] > before[0].profit[0]
    assert data.profit_interval(data.EVERYONE, "mens_all", .4, .1)[0] > before[1][0]


def test_results_from_an_older_run_give_a_helpful_message(monkeypatch, tmp_path, results):
    from nudge import config
    old = tmp_path / "old.json"
    old.write_text(json.dumps({k: v for k, v in results.items() if k != "lead_power"}), encoding="utf-8")
    monkeypatch.setattr(config, "RESULTS_JSON", old)
    assert "run_analysis.py" in page("targeting").error[0].value


def test_missing_results_give_a_helpful_message(monkeypatch, tmp_path):
    from nudge import config
    monkeypatch.setattr(config, "RESULTS_JSON", tmp_path / "missing.json")
    at = page("overview")
    assert "run_analysis.py" in at.error[0].value and not text(at)
