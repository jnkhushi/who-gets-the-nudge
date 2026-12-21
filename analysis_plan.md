# Analysis plan: Who Should Get the Nudge

**Version 1. Written before any outcome column was read.** The Git commit that adds this file is the timestamp.

## What had been seen when this was written

| Seen | Not seen |
|---|---|
| Column names, row count (64,000), rows per arm (21,307 men's / 21,387 women's / 21,306 no email), the publisher's column definitions | Any value, average or chart of `visit`, `conversion` or `spend`; any breakdown by customer attribute |

**Disclosure.** This is a 2008 experiment that has been public for years and is widely used in tutorials.
Published summaries of its overall results exist, and whoever prepares an analysis of it may have met them.
This plan therefore fixes *our* choices before *our* analysis. It is not a blind pre-registration of a new experiment.
The hypotheses H1 to H4 came from the project brief, not from looking at this file.

## Decision this analysis serves

Which customers, if any, should receive which email, once the cost of sending is counted?

## Design

- Unit of randomisation and analysis: the customer (one row each).
- Arms: Men's email, Women's email, No email (control). Intended split: one third each.
- Outcome window: two weeks after the send.
- Every comparison is by assigned arm (intention to treat). The file does not record opens or deliveries.

| Role | Columns |
|---|---|
| Assignment | `segment` |
| Pre-treatment | `recency`, `history`, `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, `channel` |
| Outcomes (post-treatment) | `visit`, `conversion`, `spend` |

## Metrics

- **Primary: spend per customer** (dollars over two weeks, counting non-buyers as $0).
  It is the only outcome that can be compared with the cost of a send. An email can raise visits and still lose money.
- Secondary: visit rate, conversion rate (buyers / all customers in the arm).

## Hypotheses

- H1: both emails raise the visit rate against no email.
- H2: the relative lift in visits is not matched by a proportional lift in spend.
- H3: effects are larger when the email matches what the customer bought in the past year.
- H4: new customers (`newbie = 1`) respond differently from established ones.

## Validity checks, run before effects

1. Row count, missing values, value ranges, `spend > 0` only when `conversion = 1`, `conversion = 1` only when `visit = 1`.
2. Exact duplicate rows are counted and **kept**. There is no customer ID, so two identical rows can be two real people.
3. SRM: chi-square test against equal thirds. Alarm threshold p < 0.001.
4. Balance: standardised mean differences (SMD) for every pre-treatment level, alarm at |SMD| > 0.1, plus one omnibus
   likelihood-ratio test (multinomial logit of arm on all pre-treatment columns).

An SRM alarm stops the analysis until explained.

## Effect estimation

Each email against control, for each of the three metrics (six tests).

- Spend: difference in means, Welch t-test, Welch 95% CI, plus a 10,000-draw percentile bootstrap CI because spend is mostly zeros with a long tail.
- Visit and conversion: difference in proportions, pooled z-test, unpooled 95% CI.
- **Holm correction across all six tests**, family-wise alpha 0.05, two-sided. Raw and adjusted p-values are both reported.
- Men's against women's is reported as a descriptive contrast outside the six-test family.

## CUPED-style adjustment

Y_adj = Y - (X - mean(X)) * theta, with theta estimated by least squares pooled over arms.

- Version A: `history` only, the closest thing in the file to a pre-period value of spend.
- Version B: all pre-treatment columns.

No post-treatment column may enter X. Report the variance reduction and the change in CI width.
The unadjusted estimate stays the headline whatever the adjustment shows.

## Segments: explore on half, confirm on the other half

- Split 50/50 within arm with `numpy.random.default_rng(20080320)`. Half A explores, Half B confirms.
- Only five attributes may be explored, all pre-treatment:
  purchase affinity (men's only / women's only / both), `newbie`, recency (1-6 / 7-12 months),
  history (below / at or above the full-file median), `channel`.
- After looking at Half A only, write two or three segment hypotheses in this file as **Version 2** and commit them.
  Only then is Half B opened by segment.
- Confirmation: OLS with an arm x segment interaction, HC1 robust errors, Holm across the confirmatory hypotheses.
- Overall effects use all customers and do not depend on the split.

## Targeting policies

1. Men's email to everyone. 2. Women's email to everyone. 3. No email.
4. **Targeted**: a rule learned on Half A and scored on Half B. For each affinity group, choose the arm with the highest
   estimated profit per customer in Half A at the base-case assumptions; choose no email if neither email is above zero.

- Profit per 1,000 customers = 1,000 x (margin x incremental spend - cost x share of customers emailed).
- **Assumptions, not data:** base case margin 40% and all-in cost $0.10 per send. Grid: margin 10% to 60%, cost $0.01 to $1.00.
- 95% CIs from a 10,000-draw bootstrap stratified by arm and affinity group.
- Policies 1 to 4 are compared on Half B, so the rule is never scored on the data that created it.

**Decision rule.** Recommend a send policy only if its profit CI against no email is above zero at the base case.
Prefer the targeted policy over the best blanket policy only if the CI of *their difference* on Half B is above zero.
Otherwise recommend the simpler blanket policy, or no send if neither qualifies.

## Follow-up power

Two-sided alpha 0.05, power 80%, using the measured spend variance. The file has no traffic data, so no duration will be claimed.

## Seed

20080320 for every random step.

---

# Version 2: segment hypotheses and policies locked

**Added after reading Half A by segment, and before reading any Half B outcome.** Half A output: `reports/half_a_exploration.csv`
(all 5 attributes, 52 estimates, nothing omitted). Everything in Version 1 still applies.

## Confirmatory segment hypotheses (tested on Half B, Holm across the three)

Metric: visit rate. Spend is reported next to it, but half-sample segments are too small to test spend interactions with useful power.

| ID | Hypothesis | Contrast tested | Half A estimate |
|---|---|---|---|
| S1 (from H3) | The women's email lifts visits more among women's-only buyers than among men's-only buyers | arm x segment, women's vs none | +8.4 vs +1.1 points |
| S2 (from H3) | The men's email lifts visits more among customers who bought both lines than among everyone else | arm x segment, men's vs none | +12.4 points among "both"; +6.4 and +8.4 in the other two groups |
| S3 (from H4) | The men's email lifts visits less among new customers than among established ones | arm x segment, men's vs none | +7.4 vs +8.4 points |

S3 is a weak lead: its Half A gap is about the size of its standard error. It is included because H4 was a starting hypothesis, not because
Half A made it look good. A non-significant S3 will be read as "not shown", not as "no difference".

## Policies: what Half A did to the plan

The Version 1 rule (best arm per affinity group at 40% margin, $0.10 cost) selects **the men's email in all three groups**.
The learned targeted policy is therefore identical to "men's email to everyone". That is a result, and it is reported as one.

Two alternatives are added so the targeting question still gets a real test. Both are fixed now:

- **Policy 4, selective send:** men's email only to groups whose Half A spend interval against no email excludes zero
  (women's-only buyers and buyers of both lines). Men's-only buyers get nothing.
- **Policy 5, matched creative:** women's email to women's-only buyers, men's email to everyone else.
  This is the policy most marketers would guess (H3).

Decision rule unchanged: either one replaces the best blanket policy only if the CI of the difference on Half B is above zero.
