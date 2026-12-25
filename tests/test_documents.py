"""Numbers quoted in the README and memo must equal the computed results."""
import re

import pandas as pd
import pytest

from nudge import config as c
from nudge.config import ROOT

DOCS = ["README.md", "reports/memo.md"]
ALL_TEXT = [*DOCS, "docs/appendix_methods.md"]


def money(v, d=2):
    return f"{'−' if v < 0 else ''}${abs(v):,.{d}f}"


@pytest.fixture(scope="module")
def quoted(results):
    e = pd.DataFrame(results["effects"]).set_index(["metric", "arm"])
    both = []
    for arm in ("mens", "womens"):
        s, v, k = (e.loc[(m, arm)] for m in ("spend", "visit", "conversion"))
        both += [f"+{money(s['diff'])}", f"{money(s.lo)} to {money(s.hi)}",
                 f"+{v['diff'] * 100:.1f} points", f"({v.lo * 100:.1f} to {v.hi * 100:.1f})",
                 f"+{k['diff'] * 100:.2f} points", f"({k.lo * 100:.2f} to {k.hi * 100:.2f})"]
    b, a = (pd.DataFrame(results[x]).set_index("policy") for x in ("policy_b", "policy_all"))
    m, mens_b, mens_all, s1 = b.loc["matched"], b.loc["mens_all"], a.loc["mens_all"], results["confirm"][0]
    matched = next(f for f in results["follow_up"] if f["policy"] == "matched")
    size = {s["mde"]: s["n_per_arm"] for s in matched["sizes"]}
    both += [f"{money(m.vs_lo, 0)} to {money(m.vs_hi, 0)}", money(m.vs_reference, 0), f"p = {results['srm']['p']:.2f}",
             money(results["cost_ceiling"]["mens_all"]), f"{s1['diff'] * 100:.1f} points", f"{size[0.5]:,}",
             f"{money(mens_b.lo, 0)} to {money(mens_b.hi, 0)}", f"{money(mens_all.lo, 0)} to {money(mens_all.hi, 0)}"]
    held, nxt, gap = results["lead_power"]["held_out"], results["next_test"], {x["arm"]: x for x in results["lift_gap"]}
    points = lambda v: f"{v * 100:.0f}".replace("-", "−")
    both += [f"lead of about {money(held['detectable'], 0)}", f"about {held['power_at_held_out_lead']:.0%} of the time", f"{nxt['n_for_held_out_gap']:,}",
             money(nxt["held_out_gap"]), f"{nxt['power_at_held_out_gap']:.0%}", f"about {nxt['simulated_power']['planned']:.0%} of the time",
             f"{points(gap['mens']['gap'])} points", f"{points(gap['mens']['lo'])} to {points(gap['mens']['hi'])}"]
    memo = [f"{money(r.profit, 0)} ({money(r.lo, 0)} to {money(r.hi, 0)})" for t in (a, b) for r in t.drop("no_email").itertuples()]
    mw = results["mens_vs_womens"]
    half = results["creative_by_half"]
    readme = [f"{points(gap['womens']['gap'])} points ({points(gap['womens']['lo'])} to {points(gap['womens']['hi'])})",
              f"{money(-half['B']['hi'])} to {money(-half['B']['lo'])}", f"opposite way by {money(half['A']['diff'])}", f"show {money(-half['All']['diff'])}",
              f"{money(.5 * c.BASE_MARGIN)} per customer", f"{money(nxt['held_out_gap'] * c.BASE_MARGIN)}",
              f"{money(mw['diff'])} more", f"{money(mw['lo'])} to {money(mw['hi'])}", f"{money(results['break_even']['mens_all'])} per send",
              f"{money(s1['spend_lo'])} to {money(s1['spend_hi'])}", f"p = {results['omnibus']['p']:.2f}",
              f"{len(results['balance'])} pre-send traits",
              *[f"visits rose {e.rel_lift['visit', 'mens']:.0%} and spend {e.rel_lift['spend', 'mens']:.0%}",
                f"{e.rel_lift['visit', 'womens']:.0%} and {e.rel_lift['spend', 'womens']:.0%}"],
              *[f"{money(x.lo, 0)} to {money(x.hi, 0)}" for x in (m, a.loc["matched"])],
              f"{money(a.loc['matched'].vs_lo, 0)} to {money(a.loc['matched'].vs_hi, 0)}"]
    return {"README.md": both + readme, "reports/memo.md": both + memo}


@pytest.mark.parametrize("doc", DOCS)
def test_quoted_numbers_match_results(doc, quoted):
    text = " ".join((ROOT / doc).read_text(encoding="utf-8").split())
    assert not [q for q in quoted[doc] if q not in text]


@pytest.mark.parametrize("doc", DOCS)
def test_limits_of_the_targeting_result_are_stated(doc):
    text = " ".join((ROOT / doc).read_text(encoding="utf-8").split())
    assert "chose the men's email for every group" in text
    assert "would not prove that targeting has no value" in text
    assert "$0.28 is not a reliable estimate" in text


@pytest.mark.parametrize("doc", ALL_TEXT)
def test_nothing_claims_spend_grew_faster_than_visits(doc):
    text = " ".join((ROOT / doc).read_text(encoding="utf-8").split())
    assert not re.search(r"spend (grew|rose|grows) (faster|more|by a larger percentage) than visits", text, re.I)


@pytest.mark.parametrize("doc", DOCS)
def test_local_links_exist(doc):
    path = ROOT / doc
    links = [x for x in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")) if not x.startswith("http")]
    assert links and not [x for x in links if not (path.parent / x).exists()]
