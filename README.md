# Who should get the nudge?

**Khushi Jain** · Product analytics case study: experiment readout and targeting decision · SQL (DuckDB), Python, Streamlit · [Live app](https://who-should-get-the-nudge-jnkhushi.streamlit.app)

**Recommendation: send the men's email to everyone, provided a send costs less than about $0.19 all-in. Do not build targeting yet: it was not shown to earn more.**
The $0.19 limit assumes the business keeps 40% of each dollar spent. Margin and send cost are not in the data, so check both first.
The case rests on all 64,000 customers; [on the held-out half alone it is not conclusive](#how-the-pre-written-rule-turned-out).

A retailer randomly split 64,000 past customers into three groups: a men's merchandise email, a women's merchandise email, or no email.
This project works out whether the emails caused extra spending, for whom, and whether choosing recipients beats emailing everyone.

![Effect of each email against no email](reports/figures/effects.png)

## What the experiment showed

| Against no email, over two weeks | Men's email | Women's email |
|---|---|---|
| **Spend per customer** (primary) | **+$0.77** (95% interval $0.49 to $1.05) | **+$0.42** ($0.17 to $0.68) |
| Visit rate | +7.7 points (7.0 to 8.3) | +4.5 points (3.9 to 5.2) |
| Conversion rate | +0.68 points (0.50 to 0.86) | +0.31 points (0.15 to 0.47) |

All six results hold after Holm correction for testing six things at once.

1. **The men's email looks stronger.** It brought in $0.35 more per customer than the women's. The interval ($0.03 to $0.66) only just clears zero, and
   this comparison was planned as descriptive, outside the six corrected tests.
2. **The extra money appears to come from more buyers, not bigger baskets.** Buyers spent about $114 each with or without the men's email.
3. **Matching the email to past purchases changes visits, but not provably spend.** The women's email raised visits 5.3 points more
   among past women's-only buyers than among men's-only buyers. The matching difference in spend was $0.14, with an interval from −$0.54 to $0.82.
4. **Targeting did not clearly beat the simple policy.** On customers held out from its design, the matched policy earned $50 more per 1,000
   than the men's email for everyone, but the interval runs from −$32 to $133.

![Profit by policy](reports/figures/policies.png)

| Hypothesis in the plan | Result |
|---|---|
| H1. Both emails raise visits | **Supported** |
| H2. Visits rise by a larger percentage than spend | **Not supported.** With the men's email visits rose 72% and spend 118%; with the women's, 43% and 65% |
| H3. A matching email works better | **Supported for visits, not shown for spend** |
| H4. New customers respond differently | **Not shown.** 0.6 points in visits, interval −1.3 to 2.4 |

## Why the recommendation has a condition

![Profit by cost and margin](reports/figures/sensitivity.png)

At a 40% margin the men's email breaks even at $0.31 per send, and its 95% interval stays above zero up to $0.19.
The number that matters is the all-in cost, including creative work and people who unsubscribe, not only the delivery fee.

## How the pre-written rule turned out

The [plan](analysis_plan.md) set two conditions at a 40% margin and $0.10 per send, and said policies would be compared on the held-out half:

| Condition | Held-out half | All customers |
|---|---|---|
| A policy's profit interval against no email is above zero | Men's to everyone: **no**, −$13 to $275. Matched: **yes**, $33 to $329 | Men's to everyone: **yes**, $94 to $321. Matched: **yes**, $97 to $324 |
| Targeting replaces the simple policy only if its *lead* is above zero | **No**, −$32 to $133 | **No**, −$69 to $76 |

Read strictly, the held-out half does not settle it: the simple policy just misses, and the matched policy pays but does not prove it beats the simple one.
I recommend the simple policy because "email everyone" was not designed on any part of the data, so all customers give its best estimate, and the
plan already used all customers for overall effects. The plan did not say this for policies, and **I made that call after seeing both numbers.**
A stricter reader could reasonably ask for the follow-up test first.

## Can the experiment be trusted?

| Check | Result | Reading |
|---|---|---|
| Sample ratio mismatch | p = 0.90 | Group sizes fit an equal three-way split |
| Balance across 18 pre-send traits and levels | Largest gap 0.016 SD; joint test p = 0.87 | Groups looked alike before the send |
| Missing or contradictory values | 0 rows | No buyer without a visit, no spend without a purchase |
| Identical rows | 6,562 surplus copies, kept | No customer ID exists, so equal rows may be different people |

The [analysis plan](analysis_plan.md) was committed before any outcome was read. Segment hypotheses were then chosen on one random half of
customers, committed, and tested on the other half. The Git history shows the order. This is a well-known public dataset, so the plan
fixes my choices in advance but is not a blind pre-registration.

## What to test next

For customers who only bought women's items in the past year, is the women's email or the men's email better? They are 45% of customers, and
the two halves of the data disagree about the answer. Detecting a $0.50 difference in spend needs **13,107 customers per group**.

## Limits

- Two weeks, one send. Unsubscribes, email fatigue, repeat sends and later purchases were not measured.
- The data is from 2008. Reuse the method, but re-measure the size of the effect.
- Opens and deliveries are not recorded, so effects are per customer assigned an email, not per email read.
- CUPED adjustment removed only 0.1% of the variance in spend. The file has no spending from the weeks just before the send.

## Explore it

- **[Live app](https://who-should-get-the-nudge-jnkhushi.streamlit.app):** five pages covering the experiment, the analysis, customer groups, sending policies under your own margin
  and cost, and the decision with a planner for the next test. Results come from `reports/`; no raw customer rows are used.
- [Memo](reports/memo.md) ([PDF](reports/memo.pdf)) · [Plain-language methods](docs/appendix_methods.md) ·
  [Notebook](notebooks/01_experiment_readout.ipynb) · [Data source](docs/data_source.md)

![Targeting strategy page of the app](reports/figures/app_targeting.png)

## Reproduce it

Needs Python 3.12. The data (4 MB) is downloaded from its publisher and checked against a checksum.

```
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python src/get_data.py            # download and verify
python src/run_analysis.py        # results.json and figures, about 15 seconds
python -m pytest                  # tests
streamlit run app/streamlit_app.py
```

| Folder | Contents |
|---|---|
| `sql/` | One DuckDB file per question: validity, arm metrics, segments, policy value |
| `src/nudge/` | Statistics, policy value, power, charts |
| `app/` | Streamlit app: `views/` has the pages, `ui/` the theme, components and data access. It calculates no statistics of its own |
| `tests/` | Statistics against reference libraries and simulation, SQL against Python, app behaviour, quoted numbers against results |
