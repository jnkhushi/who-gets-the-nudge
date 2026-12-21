# Who should get the nudge?

**Decision: send the men's email to everyone, provided a send costs less than about $0.19 all-in. Do not build targeting yet.**
The $0.19 limit assumes the business keeps 40% of each dollar spent. Margin and send cost are not in the data, so check both first.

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

1. **The men's email is the better email.** It brought in $0.35 more per customer than the women's (interval $0.03 to $0.66).
2. **The extra money comes from more buyers, not bigger baskets.** Buyers spent about $114 each with or without the men's email.
3. **Matching the email to past purchases changes visits, but not provably spend.** The women's email raised visits 5.3 points more
   among past women's-only buyers than among men's-only buyers. The matching difference in spend was $0.14, with an interval from −$0.54 to $0.82.
4. **Targeting did not clearly beat the simple policy.** On customers held out from its design, the matched policy earned $50 more per 1,000
   than the men's email for everyone, but the interval runs from −$32 to $133.

![Profit by policy](reports/figures/policies.png)

## Why the recommendation has a condition

![Profit by cost and margin](reports/figures/sensitivity.png)

At a 40% margin the men's email breaks even at $0.31 per send, and its 95% interval stays above zero up to $0.19.
The number that matters is the all-in cost, including creative work and people who unsubscribe, not only the delivery fee.

**One result cuts against the recommendation.** My pre-written rule asked for a profit interval above zero. Using all 64,000 customers, the men's email
passes: $207 per 1,000 customers, interval $94 to $321. On the held-out half alone it just misses: $128, interval −$13 to $275.
I rely on all customers because "email everyone" was not designed on any part of the data, so there is nothing to hold out from.
The plan did not spell this out, and I made that call after seeing both numbers.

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

- **App:** readout, targeting simulator with your own cost and margin, and a power calculator. It runs locally; it is not deployed yet.
- [Memo](reports/memo.md) ([PDF](reports/memo.pdf)) · [Plain-language methods](docs/appendix_methods.md) ·
  [Notebook](notebooks/01_experiment_readout.ipynb) · [Interview preparation](docs/interview_prep.md) · [Data source](docs/data_source.md)

![Targeting simulator](reports/figures/app_simulator.jpg)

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
| `app/` | Streamlit app; reads `reports/`, never raw customer rows |
| `tests/` | Statistics against reference libraries and simulation, SQL against Python, app behaviour, quoted numbers against results |
