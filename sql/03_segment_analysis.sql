-- Question: does the effect of each email depend on what the customer bought before, or on how new they are?
-- Half A was used to form hypotheses, Half B to test them. Always read the two halves separately.

-- name: segment_effects
-- Grain: half x segment x level x email arm. Control is the no-email group in the same half and level.
WITH long AS (
    SELECT half, 'affinity' AS segment_name, affinity AS level, arm, visit, spend FROM customers
    UNION ALL
    SELECT half, 'customer_type', customer_type, arm, visit, spend FROM customers
),
cell AS (
    SELECT half, segment_name, level, arm,
           COUNT(*) AS customers, AVG(visit) AS visit_rate, AVG(spend) AS spend_per_customer
    FROM long
    GROUP BY half, segment_name, level, arm
)
SELECT t.half, t.segment_name, t.level, t.arm, t.customers,
       k.customers                                 AS control_customers,
       t.visit_rate         - k.visit_rate         AS visit_diff,
       t.spend_per_customer - k.spend_per_customer AS spend_diff
FROM cell t
JOIN cell k USING (half, segment_name, level)
WHERE t.arm <> 'none' AND k.arm = 'none'
ORDER BY ALL;
