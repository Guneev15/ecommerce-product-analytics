-- ============================================================================
-- 09_cohort_retention.sql
-- Module Covered:
--   MODULE E — Customer Retention and Cohort Analysis
-- Methodology:
--   Cohort Month (M0) = Month of customer's first qualifying ('Completed') order.
--   Month Index (k) = Exact calendar months elapsed since Cohort Month.
--   Accounts for incomplete observation windows via `max_observable_months`.
-- ============================================================================

-- @query: e1_monthly_cohort_retention_matrix
WITH customer_cohorts AS (
    SELECT
        customer_id,
        strftime('%Y-%m', MIN(order_date)) AS cohort_month,
        CAST(strftime('%Y', MIN(order_date)) AS INTEGER) * 12
          + CAST(strftime('%m', MIN(order_date)) AS INTEGER) AS cohort_ym_idx
    FROM vw_qualifying_orders
    GROUP BY customer_id
),
customer_activity AS (
    SELECT DISTINCT
        qo.customer_id,
        cc.cohort_month,
        (CAST(strftime('%Y', qo.order_date) AS INTEGER) * 12
          + CAST(strftime('%m', qo.order_date) AS INTEGER)) - cc.cohort_ym_idx AS month_number,
        -- Max observable month relative to dataset end date 2025-12
        (2025 * 12 + 12) - cc.cohort_ym_idx AS max_observable_months
    FROM vw_qualifying_orders qo
    INNER JOIN customer_cohorts cc ON qo.customer_id = cc.customer_id
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id) AS cohort_size,
        MAX(max_observable_months) AS max_observable_months
    FROM customer_activity
    WHERE month_number = 0
    GROUP BY cohort_month
)
SELECT
    ca.cohort_month,
    cs.cohort_size,
    cs.max_observable_months,
    ca.month_number,
    COUNT(DISTINCT ca.customer_id) AS active_customers,
    ROUND(COUNT(DISTINCT ca.customer_id) * 100.0 / cs.cohort_size, 2) AS retention_rate_pct
FROM customer_activity ca
INNER JOIN cohort_sizes cs ON ca.cohort_month = cs.cohort_month
GROUP BY ca.cohort_month, cs.cohort_size, cs.max_observable_months, ca.month_number
ORDER BY ca.cohort_month, ca.month_number;

-- @query: e2_cohort_retention_summary_curve
-- Computes weighted average retention at each month offset using ONLY cohorts
-- that have completed the full observation window (`max_observable_months >= month_number`).
WITH customer_cohorts AS (
    SELECT
        customer_id,
        strftime('%Y-%m', MIN(order_date)) AS cohort_month,
        CAST(strftime('%Y', MIN(order_date)) AS INTEGER) * 12
          + CAST(strftime('%m', MIN(order_date)) AS INTEGER) AS cohort_ym_idx
    FROM vw_qualifying_orders
    GROUP BY customer_id
),
cohort_sizes AS (
    SELECT
        cohort_month,
        cohort_ym_idx,
        COUNT(DISTINCT customer_id) AS cohort_size,
        (2025 * 12 + 12) - cohort_ym_idx AS max_observable_months
    FROM customer_cohorts
    GROUP BY cohort_month, cohort_ym_idx
),
cohort_month_activity AS (
    SELECT
        cc.cohort_month,
        (CAST(strftime('%Y', qo.order_date) AS INTEGER) * 12
          + CAST(strftime('%m', qo.order_date) AS INTEGER)) - cc.cohort_ym_idx AS month_number,
        COUNT(DISTINCT qo.customer_id) AS retained_customers
    FROM vw_qualifying_orders qo
    INNER JOIN customer_cohorts cc ON qo.customer_id = cc.customer_id
    GROUP BY cc.cohort_month, month_number
),
eligible_months AS (
    SELECT DISTINCT month_number
    FROM cohort_month_activity
    WHERE month_number BETWEEN 0 AND 12
)
SELECT
    em.month_number,
    COUNT(DISTINCT cs.cohort_month) AS eligible_cohort_count,
    SUM(cs.cohort_size) AS total_eligible_customers,
    COALESCE(SUM(cma.retained_customers), 0) AS retained_customers,
    ROUND(COALESCE(SUM(cma.retained_customers), 0) * 100.0 / SUM(cs.cohort_size), 2) AS weighted_retention_rate_pct
FROM eligible_months em
INNER JOIN cohort_sizes cs ON cs.max_observable_months >= em.month_number
LEFT JOIN cohort_month_activity cma
       ON cma.cohort_month = cs.cohort_month
      AND cma.month_number = em.month_number
GROUP BY em.month_number
ORDER BY em.month_number;

-- @query: e3_retention_by_acquisition_category
-- Compares M1, M3, M6 retention for customers whose first purchase was in each category,
-- restricted to cohorts with >= 6 observable months (2024-01 through 2025-06) to prevent censoring bias.
WITH first_purchase AS (
    SELECT
        customer_id,
        category AS acquisition_category,
        strftime('%Y-%m', order_date) AS cohort_month,
        CAST(strftime('%Y', order_date) AS INTEGER) * 12
          + CAST(strftime('%m', order_date) AS INTEGER) AS cohort_ym_idx
    FROM (
        SELECT
            customer_id,
            category,
            order_date,
            ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date ASC, order_id ASC, gross_line_sales DESC) AS rn
        FROM vw_qualifying_order_items
    )
    WHERE rn = 1
      AND cohort_month <= '2025-06'
),
cust_months AS (
    SELECT DISTINCT
        qo.customer_id,
        fp.acquisition_category,
        (CAST(strftime('%Y', qo.order_date) AS INTEGER) * 12
          + CAST(strftime('%m', qo.order_date) AS INTEGER)) - fp.cohort_ym_idx AS month_number
    FROM vw_qualifying_orders qo
    INNER JOIN first_purchase fp ON qo.customer_id = fp.customer_id
)
SELECT
    fp.acquisition_category,
    COUNT(DISTINCT fp.customer_id) AS cohort_customers,
    ROUND(COUNT(DISTINCT CASE WHEN cm.month_number = 1 THEN cm.customer_id END) * 100.0 / COUNT(DISTINCT fp.customer_id), 2) AS m1_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN cm.month_number = 3 THEN cm.customer_id END) * 100.0 / COUNT(DISTINCT fp.customer_id), 2) AS m3_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN cm.month_number = 6 THEN cm.customer_id END) * 100.0 / COUNT(DISTINCT fp.customer_id), 2) AS m6_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN cm.month_number >= 1 THEN cm.customer_id END) * 100.0 / COUNT(DISTINCT fp.customer_id), 2) AS any_subsequent_month_retention_pct
FROM first_purchase fp
LEFT JOIN cust_months cm ON fp.customer_id = cm.customer_id
GROUP BY fp.acquisition_category
ORDER BY any_subsequent_month_retention_pct DESC;
