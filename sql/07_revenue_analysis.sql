-- ============================================================================
-- 07_revenue_analysis.sql
-- Modules Covered:
--   MODULE F — Product and Category Performance
--   MODULE H — Revenue and Sales Trends
-- ============================================================================

-- @query: f1_category_performance_scorecard
SELECT
    category,
    COUNT(DISTINCT product_id)          AS active_skus,
    COUNT(DISTINCT order_id)            AS qualifying_orders,
    COUNT(DISTINCT customer_id)         AS unique_buyers,
    SUM(quantity)                       AS units_ordered,
    SUM(return_quantity)                AS units_returned,
    SUM(quantity - return_quantity)     AS net_units_sold,
    ROUND(SUM(gross_line_sales), 2)     AS gross_sales,
    ROUND(SUM(return_amount), 2)        AS return_losses,
    ROUND(SUM(net_line_revenue), 2)     AS net_revenue,
    ROUND(SUM(net_line_revenue) * 100.0 / SUM(SUM(net_line_revenue)) OVER (), 2) AS revenue_share_pct,
    ROUND(SUM(net_line_revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS category_aov,
    ROUND(SUM(net_line_revenue) * 1.0 / NULLIF(SUM(quantity - return_quantity), 0), 2) AS avg_selling_price,
    ROUND(SUM(return_quantity) * 100.0 / NULLIF(SUM(quantity), 0), 2) AS unit_return_rate_pct
FROM vw_qualifying_order_items
GROUP BY category
ORDER BY net_revenue DESC;

-- @query: f2_subcategory_performance
SELECT
    category,
    subcategory,
    COUNT(DISTINCT product_id)      AS sku_count,
    COUNT(DISTINCT order_id)        AS qualifying_orders,
    SUM(quantity - return_quantity) AS net_units_sold,
    ROUND(SUM(net_line_revenue), 2) AS net_revenue,
    ROUND(SUM(net_line_revenue) * 100.0 / SUM(SUM(net_line_revenue)) OVER (), 2) AS revenue_share_pct,
    ROUND(SUM(return_quantity) * 100.0 / NULLIF(SUM(quantity), 0), 2) AS unit_return_rate_pct
FROM vw_qualifying_order_items
GROUP BY category, subcategory
ORDER BY net_revenue DESC;

-- @query: f3_top_10_products_by_revenue
SELECT
    ROW_NUMBER() OVER (ORDER BY net_revenue DESC) AS revenue_rank,
    product_id,
    product_name,
    category,
    subcategory,
    brand,
    catalog_unit_price,
    qualifying_orders,
    units_sold,
    units_returned,
    net_revenue,
    unit_return_rate_pct
FROM vw_product_performance
ORDER BY net_revenue DESC
LIMIT 10;

-- @query: f4_top_10_products_by_quantity
SELECT
    ROW_NUMBER() OVER (ORDER BY (units_sold - units_returned) DESC) AS volume_rank,
    product_id,
    product_name,
    category,
    subcategory,
    brand,
    catalog_unit_price,
    units_sold,
    units_returned,
    (units_sold - units_returned) AS net_units_sold,
    net_revenue
FROM vw_product_performance
ORDER BY net_units_sold DESC
LIMIT 10;

-- @query: f5_lowest_10_performing_products
SELECT
    ROW_NUMBER() OVER (ORDER BY net_revenue ASC) AS bottom_rank,
    product_id,
    product_name,
    category,
    subcategory,
    catalog_unit_price,
    qualifying_orders,
    units_sold,
    net_revenue,
    unit_return_rate_pct
FROM vw_product_performance
ORDER BY net_revenue ASC
LIMIT 10;

-- @query: h1_weekly_revenue_trends
SELECT
    strftime('%Y-W%W', order_date) AS order_week,
    MIN(order_date)                AS week_start_date,
    COUNT(DISTINCT order_id)       AS total_orders,
    COUNT(DISTINCT customer_id)    AS active_customers,
    ROUND(SUM(order_net_revenue), 2) AS net_revenue,
    ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS aov
FROM vw_qualifying_orders
GROUP BY order_week
ORDER BY order_week;

-- @query: h2_revenue_by_day_of_week
SELECT
    CAST(strftime('%w', order_date) AS INTEGER) AS dow_num,
    CASE CAST(strftime('%w', order_date) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS day_of_week,
    COUNT(DISTINCT order_id)        AS total_orders,
    ROUND(SUM(order_net_revenue), 2) AS net_revenue,
    ROUND(SUM(order_net_revenue) * 100.0 / SUM(SUM(order_net_revenue)) OVER (), 2) AS revenue_share_pct,
    ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS aov
FROM vw_qualifying_orders
GROUP BY dow_num, day_of_week
ORDER BY dow_num;

-- @query: h3_monthly_seasonality_index
WITH month_totals AS (
    SELECT
        CAST(strftime('%m', order_date) AS INTEGER) AS month_num,
        CASE CAST(strftime('%m', order_date) AS INTEGER)
            WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar'
            WHEN 4 THEN 'Apr' WHEN 5 THEN 'May' WHEN 6 THEN 'Jun'
            WHEN 7 THEN 'Jul' WHEN 8 THEN 'Aug' WHEN 9 THEN 'Sep'
            WHEN 10 THEN 'Oct' WHEN 11 THEN 'Nov' WHEN 12 THEN 'Dec'
        END AS month_name,
        COUNT(DISTINCT order_id) / 2.0 AS avg_monthly_orders,
        SUM(order_net_revenue) / 2.0   AS avg_monthly_revenue
    FROM vw_qualifying_orders
    GROUP BY month_num
),
baseline AS (
    SELECT AVG(avg_monthly_revenue) AS overall_avg_monthly_rev FROM month_totals
)
SELECT
    mt.month_num,
    mt.month_name,
    ROUND(mt.avg_monthly_orders, 1)  AS avg_monthly_orders,
    ROUND(mt.avg_monthly_revenue, 2) AS avg_monthly_revenue,
    ROUND(mt.avg_monthly_revenue / b.overall_avg_monthly_rev, 3) AS seasonality_index
FROM month_totals mt
CROSS JOIN baseline b
ORDER BY mt.month_num;

-- @query: h4_monthly_category_revenue
SELECT
    order_month,
    category,
    COUNT(DISTINCT order_id)        AS qualifying_orders,
    SUM(quantity - return_quantity) AS net_units_sold,
    ROUND(SUM(net_line_revenue), 2) AS net_revenue
FROM vw_qualifying_order_items
GROUP BY order_month, category
ORDER BY order_month, net_revenue DESC;
