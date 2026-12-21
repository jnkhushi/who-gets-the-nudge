-- Question: can this experiment be trusted before anyone looks at results?
-- Source: customers (one row per customer). The significance tests on these counts run in Python.

-- name: arm_counts
-- Grain: one row per arm. An intended equal split means share_of_total should be close to 1/3.
SELECT arm,
       COUNT(*)                                          AS customers,
       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER ()            AS share_of_total,
       COUNT(*) - SUM(COUNT(*)) OVER () / 3.0            AS gap_to_equal_split
FROM customers
GROUP BY arm
ORDER BY arm;

-- name: integrity_checks
-- Grain: one row per rule; `failing_rows` should be 0 for every rule except the duplicate count.
-- Duplicates are reported, not removed: the file has no customer ID, so equal rows may be different people.
WITH dup AS (
    SELECT COUNT(*) AS copies
    FROM customers
    GROUP BY recency, history_segment, history, mens, womens, zip_code, newbie, channel, segment,
             visit, conversion, spend
)
SELECT 'missing value in any column' AS rule,
       COUNT(*) FILTER (WHERE recency IS NULL OR history_segment IS NULL OR history IS NULL OR mens IS NULL
                           OR womens IS NULL OR zip_code IS NULL OR newbie IS NULL OR channel IS NULL
                           OR segment IS NULL OR visit IS NULL OR conversion IS NULL OR spend IS NULL) AS failing_rows
FROM customers
UNION ALL SELECT 'recency outside 1-12 months',      COUNT(*) FILTER (WHERE recency NOT BETWEEN 1 AND 12) FROM customers
UNION ALL SELECT 'history not above zero',           COUNT(*) FILTER (WHERE history <= 0) FROM customers
UNION ALL SELECT 'bought neither line last year',    COUNT(*) FILTER (WHERE affinity = 'neither') FROM customers
UNION ALL SELECT 'converted without a visit',        COUNT(*) FILTER (WHERE conversion = 1 AND visit = 0) FROM customers
UNION ALL SELECT 'spend and conversion disagree',    COUNT(*) FILTER (WHERE (spend > 0) <> (conversion = 1)) FROM customers
UNION ALL SELECT 'surplus copies of identical rows', SUM(copies - 1) FROM dup;

-- name: spend_distribution
-- Grain: one row per arm. Shows why spend needs a bootstrap check: nearly everyone is at zero.
SELECT arm,
       AVG((spend = 0)::INT)                                        AS share_zero,
       COUNT(*) FILTER (WHERE spend > 0)                            AS buyers,
       MEDIAN(spend) FILTER (WHERE spend > 0)                       AS median_order,
       QUANTILE_CONT(spend, 0.95) FILTER (WHERE spend > 0)          AS p95_order,
       MAX(spend)                                                   AS max_order,
       STDDEV_SAMP(spend)                                           AS sd_all_customers
FROM customers
GROUP BY arm
ORDER BY arm;
