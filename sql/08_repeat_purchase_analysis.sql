-- ============================================================================
-- 08_repeat_purchase_analysis.sql
-- Module Covered:
--   MODULE D — Repeat Purchase Analysis
-- Definition:
--   Repeat Customer = Customer with >= 2 distinct qualifying ('Completed')
--   orders during the observation period.
-- ============================================================================

-- @query: d1_repeat_purchase_overview
WITH global_gaps AS (
    SELECT
        AVG(avg_days_between_orders) AS overall_avg_days_between_orders
    FROM vw_customer_summary
    WHERE avg_days_between_orders IS NOT NULL
)
SELECT
    COUNT(*)                                AS total_active_customers,
    SUM(CASE WHEN is_repeat_customer = 0 THEN 1 ELSE 0 END) AS first_time_only_customers,
    SUM(CASE WHEN is_repeat_customer = 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(SUM(is_repeat_customer) * 100.0 / COUNT(*), 2)    AS repeat_purchase_rate_pct,
    ROUND(SUM(total_orders) * 1.0 / COUNT(*), 2)            AS orders_per_customer,
    ROUND(gg.overall_avg_days_between_orders, 1)            AS avg_days_between_purchases,
    ROUND(SUM(CASE WHEN is_repeat_customer = 1 THEN historical_clv ELSE 0 END), 2) AS repeat_customer_revenue,
    ROUND(SUM(CASE WHEN is_repeat_customer = 0 THEN historical_clv ELSE 0 END), 2) AS one_time_customer_revenue,
    ROUND(
        SUM(CASE WHEN is_repeat_customer = 1 THEN historical_clv ELSE 0 END) * 100.0
        / SUM(historical_clv),
        2
    ) AS repeat_revenue_share_pct
FROM vw_customer_summary cs
CROSS JOIN global_gaps gg;

-- @query: d2_repeat_purchase_by_segment
SELECT
    customer_segment,
    COUNT(*)                                AS total_customers,
    SUM(is_repeat_customer)                 AS repeat_customers,
    ROUND(SUM(is_repeat_customer) * 100.0 / COUNT(*), 2) AS repeat_purchase_rate_pct,
    ROUND(AVG(total_orders), 2)             AS avg_orders_per_customer,
    ROUND(AVG(avg_days_between_orders), 1)  AS avg_days_between_purchases,
    ROUND(SUM(CASE WHEN is_repeat_customer = 1 THEN historical_clv ELSE 0 END), 2) AS repeat_customer_revenue,
    ROUND(
        SUM(CASE WHEN is_repeat_customer = 1 THEN historical_clv ELSE 0 END) * 100.0
        / SUM(historical_clv),
        2
    ) AS repeat_revenue_share_pct
FROM vw_customer_summary
GROUP BY customer_segment
ORDER BY repeat_purchase_rate_pct DESC;

-- @query: d3_repeat_purchase_rate_by_category
-- Evaluates both:
--   (a) Within-category repeat buyers (customers with >= 2 orders containing that category)
--   (b) Overall customer repeat rate grouped by each customer's first-purchased category
WITH cust_cat_orders AS (
    SELECT
        customer_id,
        category,
        COUNT(DISTINCT order_id) AS cat_order_count,
        ROUND(SUM(net_line_revenue), 2) AS cat_net_revenue
    FROM vw_qualifying_order_items
    GROUP BY customer_id, category
),
first_order_cat AS (
    SELECT
        customer_id,
        category AS acquisition_category
    FROM (
        SELECT
            qoi.customer_id,
            qoi.category,
            ROW_NUMBER() OVER (
                PARTITION BY qoi.customer_id
                ORDER BY qoi.order_date ASC, qoi.order_id ASC, qoi.gross_line_sales DESC
            ) AS rn
        FROM vw_qualifying_order_items qoi
    )
    WHERE rn = 1
),
acq_repeat AS (
    SELECT
        foc.acquisition_category AS category,
        COUNT(*) AS acquired_customers,
        SUM(cs.is_repeat_customer) AS acquired_who_repeated,
        ROUND(SUM(cs.is_repeat_customer) * 100.0 / COUNT(*), 2) AS overall_repeat_rate_after_first_cat_pct,
        ROUND(AVG(cs.historical_clv), 2) AS avg_acquired_clv
    FROM first_order_cat foc
    INNER JOIN vw_customer_summary cs ON foc.customer_id = cs.customer_id
    GROUP BY foc.acquisition_category
)
SELECT
    cco.category,
    COUNT(DISTINCT cco.customer_id) AS category_buyers,
    SUM(CASE WHEN cco.cat_order_count >= 2 THEN 1 ELSE 0 END) AS within_category_repeat_buyers,
    ROUND(
        SUM(CASE WHEN cco.cat_order_count >= 2 THEN 1 ELSE 0 END) * 100.0
        / COUNT(DISTINCT cco.customer_id),
        2
    ) AS within_category_repeat_rate_pct,
    ROUND(SUM(cco.cat_net_revenue), 2) AS category_net_revenue,
    ar.acquired_customers,
    ar.overall_repeat_rate_after_first_cat_pct,
    ar.avg_acquired_clv
FROM cust_cat_orders cco
INNER JOIN acq_repeat ar ON cco.category = ar.category
GROUP BY cco.category, ar.acquired_customers, ar.overall_repeat_rate_after_first_cat_pct, ar.avg_acquired_clv
ORDER BY within_category_repeat_rate_pct DESC;

-- @query: d4_monthly_new_vs_returning_revenue
WITH first_orders AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM vw_qualifying_orders
    GROUP BY customer_id
),
labeled_orders AS (
    SELECT
        qo.order_month,
        qo.order_id,
        qo.customer_id,
        qo.order_net_revenue,
        CASE
            WHEN strftime('%Y-%m', fo.first_order_date) = qo.order_month THEN 'New Customer'
            ELSE 'Returning Customer'
        END AS customer_type
    FROM vw_qualifying_orders qo
    INNER JOIN first_orders fo ON qo.customer_id = fo.customer_id
)
SELECT
    order_month,
    COUNT(DISTINCT CASE WHEN customer_type = 'New Customer' THEN order_id END) AS new_customer_orders,
    COUNT(DISTINCT CASE WHEN customer_type = 'Returning Customer' THEN order_id END) AS returning_customer_orders,
    ROUND(SUM(CASE WHEN customer_type = 'New Customer' THEN order_net_revenue ELSE 0 END), 2) AS new_customer_revenue,
    ROUND(SUM(CASE WHEN customer_type = 'Returning Customer' THEN order_net_revenue ELSE 0 END), 2) AS returning_customer_revenue,
    ROUND(
        SUM(CASE WHEN customer_type = 'Returning Customer' THEN order_net_revenue ELSE 0 END) * 100.0
        / SUM(order_net_revenue),
        2
    ) AS returning_revenue_share_pct
FROM labeled_orders
GROUP BY order_month
ORDER BY order_month;
