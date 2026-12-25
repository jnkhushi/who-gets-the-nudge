"""Write and execute the walkthrough notebook. The logic stays in src/nudge."""
import nbformat as nbf
from nbclient import NotebookClient

from nudge.config import ROOT

MD, PY = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
CELLS = [
    MD("# Experiment readout, step by step\n\nFollows `analysis_plan.md`. Functions live in `src/nudge`; this notebook shows the order and the reasoning."),
    PY("import sys; sys.path.insert(0, '../src')\nimport pandas as pd\nfrom nudge import config as c, data, policy, power, stats\nimport run_analysis\n"
       "pd.set_option('display.precision', 4)\ndf = data.load(); con = data.connect(df)\ndf[['arm', 'affinity', 'customer_type', 'half']].describe()"),
    MD("## 1. Is the experiment valid?\n\nChecked before any effect. Every rule should show 0 failing rows except the duplicate count, which is reported and kept."),
    PY("v = data.run_sql(con, '01_assignment_and_validity.sql')\ndisplay(v['arm_counts'], v['integrity_checks'])\n"
       "print('SRM chi2, p:', stats.srm_test(v['arm_counts'].customers))\nprint('Joint balance test:', stats.omnibus_balance(df))\nstats.balance_table(df)"),
    MD("## 2. What does spend look like?\n\nAbout 99% of customers spend nothing, so the bootstrap is a useful check on the t interval."),
    PY("v['spend_distribution']"),
    MD("## 3. Effects against no email\n\nSix planned tests, Holm-adjusted together. `lo`/`hi` are standard intervals, `boot_lo`/`boot_hi` the bootstrap."),
    PY("stats.effect_table(df)[['metric','arm','mean_treat','mean_control','diff','lo','hi','boot_lo','boot_hi','rel_lift','p','p_holm']]"),
    MD("### Did spend grow faster than visits? (H2)\n\nBoth lifts come from the same customers, so they are resampled together. Both intervals include zero, so the data can't say."),
    PY("stats.lift_gap(df)"),
    MD("## 4. CUPED\n\nOnly pre-send columns are used. The variance reduction on spend is close to zero, so the unadjusted result stays the headline."),
    PY("stats.cuped_table(df)[['metric','arm','version','raw_diff','adj_diff','variance_reduction','ci_width_change']]"),
    MD("## 5. Segments: confirm on Half B\n\nHypotheses were committed after reading Half A only (`analysis_plan.md`, Version 2)."),
    PY("run_analysis.confirm_segments(df[df.half == 'B'])"),
    MD("The two halves disagree about which email is better for women's-only buyers. This is why the split was worth its cost in sample size."),
    PY("pd.DataFrame(run_analysis.creative_by_half(df)).T"),
    MD("## 6. Policy value\n\nThe rule learned on Half A picks the men's email everywhere, which makes it the blanket policy. The two alternatives are scored on Half B."),
    PY("print('Learned rule:', policy.learn_rule(df[df.half == 'A']))\ncells = policy.cells(df)\npolicy.PolicyValue(cells[cells.half == 'B']).table()"),
    PY("data.run_sql(con, '04_policy_value.sql', margin=c.BASE_MARGIN, cost=c.BASE_COST)['policy_value']  # independent check in SQL"),
    MD("How large a lead could the matched policy have had without being noticed? `detectable` is the lead found 80% of the time. A lead that was not shown is not a lead that was ruled out."),
    PY("pd.DataFrame(run_analysis.lead_power(df)).T"),
    MD("## 7. Size of the follow-up test\n\n`n_per_arm` randomises only the customers the two policies treat differently. `n_whole_base` randomises everyone and needs far more."),
    PY("pd.DataFrame([dict(policy=f['policy'], group=f['group'], **s) for f in run_analysis.follow_up(df) for s in f['sizes']])"),
    MD("The proposed size suits a $0.50 gap. The held-out half's gap is shown as a scenario, not a forecast, because the other half points the opposite way."),
    PY("run_analysis.next_test(df)"),
]

if __name__ == "__main__":
    nb = nbf.v4.new_notebook(cells=CELLS, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    for i, cell in enumerate(nb.cells):
        cell["id"] = f"cell-{i:02d}"
    path = ROOT / "notebooks" / "01_experiment_readout.ipynb"
    NotebookClient(nb, timeout=180, resources={"metadata": {"path": str(path.parent)}}).execute()
    nbf.write(nb, path)
    print("Executed", path.name)
