# Email experiment readout

**To:** Lifecycle marketing and product · **From:** Khushi Jain · **Data:** Hillstrom email test, 2008 (portfolio case study)

## Recommendation

**Send the men's email to all customers if a send costs less than about $0.19 all-in. Do not invest in targeting yet.**
The limit assumes a 40% margin. Finance should confirm the margin, and lifecycle marketing the true cost of a send, before launch.
The case rests on all 64,000 customers. On the held-out half alone it is not conclusive (see Risks).

## Question and design

Did the emails cause more visits and spending, for whom, and which sending policy earns the most after costs?
64,000 customers who had bought in the past year were randomly assigned to a men's email, a women's email or no email, then followed for two weeks.
The primary metric is spend per customer, counting non-buyers as zero, because it is the only one that can be set against the cost of a send.

## Is the test valid?

Yes, on every check available. Group sizes match an equal split (p = 0.90). The largest pre-send difference between groups is 0.016 standard
deviations. No values are missing or contradictory.

## What the emails did

| Against no email | Men's email | Women's email |
|---|---|---|
| Spend per customer | +$0.77 ($0.49 to $1.05) | +$0.42 ($0.17 to $0.68) |
| Visit rate | +7.7 points (7.0 to 8.3) | +4.5 points (3.9 to 5.2) |
| Conversion rate | +0.68 points (0.50 to 0.86) | +0.31 points (0.15 to 0.47) |

Brackets are 95% intervals. All six pass Holm correction. The men's gain appears to come from more people buying; the
average order did not grow. The men's email earned $0.35 more spend per customer than the women's ($0.03 to $0.66), a descriptive comparison that only just clears zero.

![Effects](figures/effects.png)

## Did it depend on the customer?

Three comparisons were chosen on one half of customers and tested on the other half.

- **Shown, for visits:** the women's email lifts visits 5.3 points more among women's-only buyers than men's-only buyers. The men's email
  lifts visits 7.9 points more among customers who bought both lines than among everyone else.
- **Not shown:** new and established customers responding differently (0.6 points, interval −1.3 to 2.4).
- **Not shown for spend, in any comparison.** This does not prove the spend effects are equal. Half-sample groups are too small to tell.

## Which policy earns the most?

Profit per 1,000 customers against sending nothing, at a 40% margin and $0.10 per send. Both are assumptions.

| Policy | Held-out half | All customers |
|---|---|---|
| Men's email to everyone | $128 (−$13 to $275) | $207 ($94 to $321) |
| Women's email to everyone | $53 (−$75 to $187) | $70 (−$30 to $172) |
| Men's email, skipping men's-only buyers | $19 (−$77 to $117) | $129 ($48 to $212) |
| Email matched to past purchases | $178 ($33 to $329) | $210 ($97 to $324) |

The matched policy has the highest estimate, but its lead over the men's email for everyone is $50 on the held-out half (−$32 to $133) and $3 on
all customers. Targeting may be better, but this test does not show it, so it does not yet justify two campaigns and a targeting rule.

## Risks and limits

- The pre-written rule asked for a profit interval above zero, with policies compared on the held-out half. There, the recommended policy just
  misses (−$13 to $275), while the matched policy passes against no email but not against the men's email. The recommendation relies on
  the full sample because a send-to-everyone policy was not designed on any part of the data. That choice was made after seeing both numbers.
- Unsubscribes, fatigue and purchases after two weeks are not measured. They could lower or raise the true value.
- The test is from 2008 and covers one send. Re-measure before relying on the size of the effect.

## Next experiment

Randomise **women's-only buyers** (45% of customers) between the men's and women's email, with spend per customer as the primary metric.
Detecting a $0.50 difference at 80% power and 5% significance needs 13,107 customers per group; $0.25 needs 52,427.
Add unsubscribe rate as a guardrail. There is no send-volume data, so the duration cannot be estimated yet.
