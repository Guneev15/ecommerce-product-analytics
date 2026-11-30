-- ============================================================================
-- 06_customer_analysis.sql
-- Modules Covered:
--   MODULE B — Customer Purchasing Behaviour
--   MODULE C — Customer Lifetime Value (CLV)
-- Note: CLV is strictly Historical Net Revenue Generated During Observation
--       Period (2024-01-01 to 2025-12-31), NOT predictive future CLV.
-- ============================================================================

-- @query: b1_customer_order_distribution
WITH cust_buckets AS (
    SELECT
        customer_id,
        total_orders,
        historical_clv,
        CASE
            WHEN total_orders = 1 THEN '1 Order (One-Time)'
            WHEN total_orders = 2 THEN '2 Orders'
            WHEN total_orders BETWEEN 3 AND 4 THEN '3-4 Orders'
            WHEN total_orders BETWEEN 5 AND 9 THEN '5-9 Orders'
            ELSE '10+ Orders'
        END AS order_frequency_bucket,
        CASE
            WHEN total_orders = 1 THEN 1
            WHEN total_orders = 2 THEN 2
            WHEN total_orders BETWEEN 3 AND 4 THEN 3
            WHEN total_orders BETWEEN 5 AND 9 THEN 4
            ELSE 5
        END AS sort_order
    FROM vw_customer_summary
)
SELECT
    order_frequency_bucket,
    COUNT(*)                            AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_customers,
    ROUND(SUM(historical_clv), 2)       AS total_net_revenue,
    ROUND(SUM(historical_clv) * 100.0 / SUM(SUM(historical_clv)) OVER (), 2) AS pct_of_revenue,
    ROUND(AVG(historical_clv), 2)       AS avg_clv
FROM cust_buckets
GROUP BY order_frequency_bucket, sort_order
ORDER BY sort_order;

-- @query: b2_top_customers_by_spend_and_frequency
WITH ranked_customers AS (
    SELECT
        customer_id,
        customer_name,
        customer_segment,
        location,
        total_orders,
        total_units,
        historical_clv,
        customer_aov,
        first_purchase_date,
        last_purchase_date,
        avg_days_between_orders,
        RANK() OVER (ORDER BY historical_clv DESC) AS spend_rank,
        DENSE_RANK() OVER (ORDER BY total_orders DESC, historical_clv DESC) AS frequency_rank
    FROM vw_customer_summary
)
SELECT
    spend_rank,
    frequency_rank,
    customer_id,
    customer_name,
    customer_segment,
    location,
    total_orders,
    total_units,
    historical_clv,
    customer_aov,
    first_purchase_date,
    last_purchase_date,
    avg_days_between_orders
FROM ranked_customers
WHERE spend_rank <= 25
ORDER BY spend_rank;

-- @query: b3_high_spend_low_frequency_customers
WITH thresholds AS (
    SELECT
        AVG(customer_aov) AS overall_avg_aov
    FROM vw_customer_summary
)
SELECT
    cs.customer_id,
    cs.customer_name,
    cs.customer_segment,
    cs.location,
    cs.total_orders,
    cs.historical_clv,
    cs.customer_aov,
    cs.last_purchase_date,
    cs.recency_days
FROM vw_customer_summary cs
CROSS JOIN thresholds t
WHERE cs.total_orders <= 2
  AND cs.customer_aov >= t.overall_avg_aov * 2.5
ORDER BY cs.historical_clv DESC
LIMIT 25;

-- @query: b4_purchase_interval_by_segment
WITH order_gaps AS (
    SELECT
        o.customer_id,
        o.customer_segment,
        o.order_id,
        o.order_date,
        LAG(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_id) AS prev_order_date,
        LEAD(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_id) AS next_order_date,
        ROW_NUMBER() OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_id) AS order_seq
    FROM vw_qualifying_orders o
)
SELECT
    customer_segment,
    COUNT(*) AS repeat_order_transitions,
    ROUND(AVG(julianday(order_date) - julianday(prev_order_date)), 1) AS avg_days_between_purchases,
    MIN(CAST(julianday(order_date) - julianday(prev_order_date) AS INTEGER)) AS min_days_gap,
    MAX(CAST(julianday(order_date) - julianday(prev_order_date) AS INTEGER)) AS max_days_gap
FROM order_gaps
WHERE prev_order_date IS NOT NULL
GROUP BY customer_segment
ORDER BY avg_days_between_purchases;

-- @query: c1_clv_distribution_and_top_bottom_deciles
WITH ordered_clv AS (
    SELECT
        customer_id,
        historical_clv,
        ROW_NUMBER() OVER (ORDER BY historical_clv ASC, customer_id ASC) AS rn,
        COUNT(*) OVER () AS n_total,
        NTILE(10) OVER (ORDER BY historical_clv ASC, customer_id ASC) AS clv_decile
    FROM vw_customer_summary
),
median_calc AS (
    SELECT ROUND(AVG(historical_clv), 2) AS median_clv
    FROM ordered_clv
    WHERE rn IN ((n_total + 1) / 2, (n_total + 2) / 2)
),
summary_stats AS (
    SELECT
        COUNT(*) AS total_customers,
        ROUND(AVG(historical_clv), 2) AS mean_clv,
        ROUND(MIN(historical_clv), 2) AS min_clv,
        ROUND(MAX(historical_clv), 2) AS max_clv,
        ROUND(SUM(historical_clv), 2) AS total_clv_revenue,
        ROUND(AVG(CASE WHEN clv_decile = 10 THEN historical_clv END), 2) AS top_10_pct_avg_clv,
        ROUND(SUM(CASE WHEN clv_decile = 10 THEN historical_clv ELSE 0 END), 2) AS top_10_pct_revenue,
        ROUND(AVG(CASE WHEN clv_decile = 1 THEN historical_clv END), 2) AS bottom_10_pct_avg_clv,
        ROUND(SUM(CASE WHEN clv_decile = 1 THEN historical_clv ELSE 0 END), 2) AS bottom_10_pct_revenue
    FROM ordered_clv
)
SELECT
    s.total_customers,
    s.mean_clv,
    m.median_clv,
    s.min_clv,
    s.max_clv,
    s.total_clv_revenue,
    s.top_10_pct_avg_clv,
    s.top_10_pct_revenue,
    ROUND(s.top_10_pct_revenue * 100.0 / s.total_clv_revenue, 2) AS top_10_pct_revenue_share_pct,
    s.bottom_10_pct_avg_clv,
    s.bottom_10_pct_revenue,
    ROUND(s.bottom_10_pct_revenue * 100.0 / s.total_clv_revenue, 2) AS bottom_10_pct_revenue_share_pct
FROM summary_stats s
CROSS JOIN median_calc m;

-- @query: c2_clv_by_customer_segment
SELECT
    customer_segment,
    COUNT(*)                            AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(historical_clv), 2)       AS total_net_revenue,
    ROUND(SUM(historical_clv) * 100.0 / SUM(SUM(historical_clv)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(historical_clv), 2)       AS avg_clv,
    ROUND(AVG(total_orders), 2)         AS avg_orders_per_customer,
    ROUND(AVG(customer_aov), 2)         AS avg_order_value
FROM vw_customer_summary
GROUP BY customer_segment
ORDER BY total_net_revenue DESC;

-- @query: c3_clv_by_acquisition_cohort
SELECT
    strftime('%Y-%m', first_purchase_date) AS cohort_month,
    COUNT(*)                            AS cohort_customers,
    ROUND(SUM(historical_clv), 2)       AS cohort_total_revenue,
    ROUND(AVG(historical_clv), 2)       AS avg_clv,
    ROUND(AVG(total_orders), 2)         AS avg_orders_per_customer,
    ROUND(SUM(is_repeat_customer) * 100.0 / COUNT(*), 2) AS cohort_repeat_rate_pct
FROM vw_customer_summary
GROUP BY cohort_month
ORDER BY cohort_month;

-- @query: c4_clv_decile_pareto
WITH deciles AS (
    SELECT
        customer_id,
        total_orders,
        historical_clv,
        NTILE(10) OVER (ORDER BY historical_clv ASC, customer_id ASC) AS clv_decile
    FROM vw_customer_summary
)
SELECT
    clv_decile,
    COUNT(*)                        AS customer_count,
    ROUND(MIN(historical_clv), 2)   AS min_clv,
    ROUND(MAX(historical_clv), 2)   AS max_clv,
    ROUND(AVG(historical_clv), 2)   AS avg_clv,
    ROUND(AVG(total_orders), 2)     AS avg_orders,
    ROUND(SUM(historical_clv), 2)   AS decile_revenue,
    ROUND(SUM(historical_clv) * 100.0 / SUM(SUM(historical_clv)) OVER (), 2) AS revenue_share_pct
FROM deciles
GROUP BY clv_decile
ORDER BY clv_decile DESC;
