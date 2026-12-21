-- Question: which sending policy earns the most after the cost of sending?
-- Parameters: $margin (share of spend kept) and $cost (dollars per send). Both are assumptions, not data.
-- Scored on Half B only, because Half A was used to design the targeted policies.

-- name: policy_value
-- Grain: one row per policy.
WITH cell AS (
    SELECT affinity, arm, AVG(spend) AS mean_spend
    FROM customers WHERE half = 'B'
    GROUP BY affinity, arm
),
weight AS (                               -- share of all customers in each purchase group
    SELECT affinity, COUNT(*) * 1.0 / SUM(COUNT(*)) OVER () AS w
    FROM customers WHERE half = 'B'
    GROUP BY affinity
),
policy(policy, affinity, arm) AS (        -- which arm each policy gives each group
    VALUES ('mens_all','mens_only','mens'),     ('mens_all','womens_only','mens'),     ('mens_all','both','mens'),
           ('womens_all','mens_only','womens'), ('womens_all','womens_only','womens'), ('womens_all','both','womens'),
           ('no_email','mens_only','none'),     ('no_email','womens_only','none'),     ('no_email','both','none'),
           ('selective','mens_only','none'),    ('selective','womens_only','mens'),    ('selective','both','mens'),
           ('matched','mens_only','mens'),      ('matched','womens_only','womens'),    ('matched','both','mens')
)
SELECT p.policy,
       SUM(w.w * (p.arm <> 'none')::INT)                                   AS share_emailed,
       1000 * SUM(w.w * (t.mean_spend - k.mean_spend))                     AS incremental_spend_per_1000,
       1000 * SUM(w.w * ($margin * (t.mean_spend - k.mean_spend)
                         - $cost * (p.arm <> 'none')::INT))                AS profit_per_1000
FROM policy p
JOIN weight w USING (affinity)
JOIN cell t ON t.affinity = p.affinity AND t.arm = p.arm
JOIN cell k ON k.affinity = p.affinity AND k.arm = 'none'
GROUP BY p.policy
ORDER BY profit_per_1000 DESC;
