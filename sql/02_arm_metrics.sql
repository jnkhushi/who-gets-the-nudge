-- Question: what did each arm do, and how far is each email from no email?
-- Denominator is every customer assigned to the arm (intention to treat), never only visitors or buyers.

-- name: arm_metrics
-- Grain: one row per arm.
WITH per_arm AS (
    SELECT arm,
           COUNT(*)                          AS customers,
           AVG(visit)                        AS visit_rate,
           AVG(conversion)                   AS conversion_rate,
           AVG(spend)                        AS spend_per_customer,
           SUM(spend) / NULLIF(SUM(conversion), 0) AS spend_per_buyer
    FROM customers
    GROUP BY arm
)
SELECT t.*,
       t.visit_rate         - k.visit_rate         AS visit_diff,
       t.conversion_rate    - k.conversion_rate    AS conversion_diff,
       t.spend_per_customer - k.spend_per_customer AS spend_diff,
       t.visit_rate         / k.visit_rate - 1     AS visit_lift,
       t.conversion_rate    / k.conversion_rate - 1 AS conversion_lift,
       t.spend_per_customer / k.spend_per_customer - 1 AS spend_lift
FROM per_arm t
CROSS JOIN (SELECT * FROM per_arm WHERE arm = 'none') k
ORDER BY t.arm;
