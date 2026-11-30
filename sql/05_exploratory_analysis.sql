-- ============================================================================
-- 05_exploratory_analysis.sql
-- Modules Covered:
--   MODULE A — Overall Business Performance
--   MODULE I — Returns and Cancellations
-- ============================================================================

-- @query: a1_overall_business_kpis
WITH order_stats AS (
    SELECT
        COUNT(DISTINCT order_id)            AS total_qualifying_orders,
        COUNT(DISTINCT customer_id)         AS total_active_customers,
        SUM(total_units)                    AS total_units_ordered,
        SUM(returned_units)                 AS total_units_returned,
        ROUND(SUM(order_gross_sales), 2)    AS gross_completed_sales,
        ROUND(SUM(order_net_revenue), 2)    AS total_net_revenue,
        ROUND(SUM(shipping_cost), 2)        AS total_shipping_collected,
        ROUND(AVG(line_item_count), 2)      AS avg_items_per_order,
        ROUND(AVG(total_units), 2)          AS avg_units_per_order
    FROM vw_qualifying_orders
)
SELECT
    total_net_revenue,
    gross_completed_sales,
    ROUND(gross_completed_sales - total_net_revenue, 2) AS total_return_loss,
    total_qualifying_orders,
    total_active_customers,
    total_units_ordered,
    total_units_returned,
    total_units_ordered - total_units_returned AS net_units_sold,
    ROUND(total_net_revenue * 1.0 / total_qualifying_orders, 2) AS average_order_value,
    ROUND(total_net_revenue * 1.0 / total_active_customers, 2)  AS revenue_per_customer,
    avg_items_per_order,
    avg_units_per_order,
    total_shipping_collected
FROM order_stats;

-- @query: a2_monthly_performance_and_growth
WITH monthly AS (
    SELECT
        order_month,
        total_orders,
        active_customers,
        new_customers,
        returning_customers,
        total_units,
        net_revenue,
        aov
    FROM vw_monthly_kpis
)
SELECT
    order_month,
    total_orders,
    active_customers,
    new_customers,
    returning_customers,
    total_units,
    net_revenue,
    aov,
    LAG(net_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY order_month)) * 100.0
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_revenue_growth_pct,
    LAG(total_orders) OVER (ORDER BY order_month) AS prev_month_orders,
    ROUND(
        (total_orders - LAG(total_orders) OVER (ORDER BY order_month)) * 100.0
        / NULLIF(LAG(total_orders) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_order_growth_pct
FROM monthly
ORDER BY order_month;

-- @query: a3_quarterly_yoy_performance
WITH quarterly AS (
    SELECT
        CAST(strftime('%Y', order_date) AS INTEGER) AS order_year,
        ((CAST(strftime('%m', order_date) AS INTEGER) - 1) / 3) + 1 AS order_quarter,
        COUNT(DISTINCT order_id)            AS total_orders,
        COUNT(DISTINCT customer_id)         AS active_customers,
        ROUND(SUM(order_net_revenue), 2)    AS net_revenue,
        ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS aov
    FROM vw_qualifying_orders
    GROUP BY order_year, order_quarter
)
SELECT
    order_year || '-Q' || order_quarter AS year_quarter,
    order_year,
    order_quarter,
    total_orders,
    active_customers,
    net_revenue,
    aov,
    LAG(net_revenue) OVER (PARTITION BY order_quarter ORDER BY order_year) AS prior_year_quarter_rev,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (PARTITION BY order_quarter ORDER BY order_year)) * 100.0
        / NULLIF(LAG(net_revenue) OVER (PARTITION BY order_quarter ORDER BY order_year), 0),
        2
    ) AS yoy_revenue_growth_pct,
    ROUND(
        (total_orders - LAG(total_orders) OVER (PARTITION BY order_quarter ORDER BY order_year)) * 100.0
        / NULLIF(LAG(total_orders) OVER (PARTITION BY order_quarter ORDER BY order_year), 0),
        2
    ) AS yoy_order_growth_pct
FROM quarterly
ORDER BY order_year, order_quarter;

-- @query: a4_annual_yoy_summary
WITH annual AS (
    SELECT
        strftime('%Y', order_date)          AS order_year,
        COUNT(DISTINCT order_id)            AS total_orders,
        COUNT(DISTINCT customer_id)         AS active_customers,
        SUM(total_units)                    AS total_units,
        ROUND(SUM(order_net_revenue), 2)    AS net_revenue,
        ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS aov
    FROM vw_qualifying_orders
    GROUP BY order_year
)
SELECT
    order_year,
    total_orders,
    active_customers,
    total_units,
    net_revenue,
    aov,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY order_year)) * 100.0
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_year), 0),
        2
    ) AS yoy_revenue_growth_pct,
    ROUND(
        (total_orders - LAG(total_orders) OVER (ORDER BY order_year)) * 100.0
        / NULLIF(LAG(total_orders) OVER (ORDER BY order_year), 0),
        2
    ) AS yoy_order_growth_pct,
    ROUND(
        (aov - LAG(aov) OVER (ORDER BY order_year)) * 100.0
        / NULLIF(LAG(aov) OVER (ORDER BY order_year), 0),
        2
    ) AS yoy_aov_growth_pct
FROM annual
ORDER BY order_year;

-- @query: i1_returns_and_cancellations_overview
WITH order_status_counts AS (
    SELECT
        COUNT(*) AS total_all_orders,
        SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
        SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders
    FROM orders
),
cancelled_value AS (
    SELECT ROUND(SUM(oi.total_sales), 2) AS cancelled_gross_value
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status = 'Cancelled'
),
return_totals AS (
    SELECT
        SUM(oi.quantity) AS delivered_units,
        ROUND(SUM(oi.total_sales), 2) AS gross_completed_sales,
        SUM(COALESCE(r.return_quantity, 0)) AS returned_units,
        ROUND(SUM(COALESCE(r.return_amount, 0.0)), 2) AS return_revenue_lost,
        COUNT(DISTINCT r.order_id) AS orders_with_returns
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status = 'Completed'
)
SELECT
    osc.total_all_orders,
    osc.completed_orders,
    osc.cancelled_orders,
    ROUND(osc.cancelled_orders * 100.0 / osc.total_all_orders, 2) AS cancellation_rate_pct,
    cv.cancelled_gross_value,
    rt.delivered_units,
    rt.returned_units,
    ROUND(rt.returned_units * 100.0 / rt.delivered_units, 2) AS unit_return_rate_pct,
    rt.orders_with_returns,
    ROUND(rt.orders_with_returns * 100.0 / osc.completed_orders, 2) AS order_return_rate_pct,
    rt.gross_completed_sales,
    rt.return_revenue_lost,
    ROUND(rt.return_revenue_lost * 100.0 / rt.gross_completed_sales, 2) AS revenue_return_rate_pct
FROM order_status_counts osc
CROSS JOIN cancelled_value cv
CROSS JOIN return_totals rt;

-- @query: i2_returns_by_category
SELECT
    category,
    COUNT(DISTINCT order_id)        AS qualifying_orders,
    SUM(quantity)                   AS delivered_units,
    SUM(return_quantity)            AS returned_units,
    ROUND(SUM(return_quantity) * 100.0 / NULLIF(SUM(quantity), 0), 2) AS unit_return_rate_pct,
    ROUND(SUM(gross_line_sales), 2) AS gross_sales,
    ROUND(SUM(return_amount), 2)    AS return_revenue_lost,
    ROUND(SUM(return_amount) * 100.0 / NULLIF(SUM(gross_line_sales), 0), 2) AS revenue_return_rate_pct
FROM vw_qualifying_order_items
GROUP BY category
ORDER BY unit_return_rate_pct DESC;

-- @query: i3_top_returned_products
SELECT
    product_id,
    product_name,
    category,
    subcategory,
    units_sold,
    units_returned,
    unit_return_rate_pct,
    return_losses,
    net_revenue
FROM vw_product_performance
WHERE units_sold >= 100
ORDER BY unit_return_rate_pct DESC, return_losses DESC
LIMIT 15;

-- @query: i4_return_reasons_breakdown
SELECT
    r.return_reason,
    COUNT(*)                        AS return_line_count,
    SUM(r.return_quantity)          AS returned_units,
    ROUND(SUM(r.return_amount), 2)  AS return_revenue_lost,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_of_returns_pct
FROM returns r
GROUP BY r.return_reason
ORDER BY return_revenue_lost DESC;

-- @query: i5_monthly_returns_and_cancellations
WITH monthly_orders AS (
    SELECT
        strftime('%Y-%m', order_date) AS order_month,
        COUNT(*) AS all_orders,
        SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders
    FROM orders
    GROUP BY order_month
),
monthly_returns AS (
    SELECT
        order_month,
        SUM(quantity) AS delivered_units,
        SUM(return_quantity) AS returned_units,
        ROUND(SUM(return_amount), 2) AS return_revenue_lost
    FROM vw_qualifying_order_items
    GROUP BY order_month
)
SELECT
    mo.order_month,
    mo.all_orders,
    mo.cancelled_orders,
    ROUND(mo.cancelled_orders * 100.0 / mo.all_orders, 2) AS cancellation_rate_pct,
    mr.delivered_units,
    mr.returned_units,
    ROUND(mr.returned_units * 100.0 / mr.delivered_units, 2) AS unit_return_rate_pct,
    mr.return_revenue_lost
FROM monthly_orders mo
INNER JOIN monthly_returns mr ON mo.order_month = mr.order_month
ORDER BY mo.order_month;
