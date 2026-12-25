# Methods in plain language

## Sample ratio mismatch (SRM)

**What it is.** If customers are split three ways at random, the groups should be almost the same size. SRM asks whether the actual sizes are
further apart than chance allows.

**Why it matters.** Uneven groups usually mean something broke: lost records, a faulty assignment, or one group being filtered. Then the
comparison is unsafe however good the results look.

**Here.** 21,307, 21,387 and 21,306. A chi-square test gives p = 0.90, so there is no sign of a problem. Passing is necessary, not sufficient,
so the groups' traits before the send were compared as well.

## Confidence intervals and the bootstrap

About 99% of customers spent nothing, and a few spent up to $499. Averages of such data can behave badly, so spend has two intervals: a standard
one (Welch) and a bootstrap, which re-draws customers 10,000 times and looks at how much the answer moves. They agree within a cent for both
emails, so the standard interval is safe to quote.

## CUPED

**What it is.** Some of the noise in spending is predictable from what customers did before the test. CUPED subtracts that predictable part,
which narrows the interval without biasing the answer.

**The formula.** adjusted spend = spend − θ × (history − average history), with θ from a regression over all groups together.

**When it is valid.** Only with information fixed before the send. Using visits, for example, would remove part of the effect itself.

**Here.** The pre-send columns together removed 0.1% of the variance in spend and 2.6% to 2.9% in visits. The interval for spend became 0.06%
narrower. It is a valid adjustment that did not help, because yearly history says little about who buys in one particular fortnight. The usual
CUPED input, the same metric in the weeks before the test, is not in this file.

## Holm correction

**The problem.** Test six independent things at a 5% error rate and the chance of at least one false alarm is about 26%.

**What Holm does.** It sorts the p-values and holds the smallest to the strictest standard (multiplied by 6), the next by 5, and so on. The chance
of any false alarm stays at or below 5%.

**Here.** The largest adjusted p-value is 0.0011, so all six results survive.

## Explore on half, confirm on half

**The problem.** Look at enough customer groups and one will seem special by luck.

**What was done.** Half the customers were used to look for patterns. Three were written down and committed. The other half, untouched until then,
tested them.

**Why it was worth it.** Among women's-only buyers, the first half said the men's email earned $0.25 more than the women's; the second half said $0.28
less. Neither gap is statistically clear. Someone using only one half could have reported noise as a finding.

## How policy profit is calculated

Profit per customer = margin × extra spend − cost × share of customers emailed. Extra spend is measured separately in each purchase group, against
customers in the same group who got no email, then averaged by group size. This works without rerunning the experiment because every kind of
customer was randomly given every email.

## Sample size

Customers per group = (1.96 + 0.84)² × (variance in group 1 + variance in group 2) ÷ (difference to detect)². Halving the difference takes four times
the customers.

The formula uses the spread measured in this experiment. If an email works by creating more buyers, the spread rises as well, so real power is a
little lower: about 73% instead of 80% for the proposed test, from 20,000 simulated tests.

## Power

**What it is.** The chance that a test finds a real difference of a given size. A test with 35% power misses that difference about two times in three.

**Why it matters here.** "Not shown" can mean there is no difference or that the test was too small to see it. The held-out half had 80% power only for
a targeting lead of about $118 per 1,000 customers, more than twice the $50 it observed.

## Comparing the lift in spend with the lift in visits

Spend rose 118% and visits 72% with the men's email, but the same customers are behind both numbers, and spend is far noisier. Each of 10,000 bootstrap
draws re-drew customers once and recalculated both lifts together. The gap is 46 points for the men's email (−7 to 121) and 22 for the
women's (−19 to 82). Both intervals include zero, so neither can be said to have grown faster.
