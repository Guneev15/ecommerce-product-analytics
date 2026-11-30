-- ============================================================================
-- 11_business_views.sql
-- Purpose: Reusable analytical views enforcing canonical KPI definitions
--          across all SQL modules and BI exports.
-- ============================================================================

DROP VIEW IF EXISTS vw_qualifying_order_items;
DROP VIEW IF EXISTS vw_qualifying_orders;
DROP VIEW IF EXISTS vw_customer_summary;
DROP VIEW IF EXISTS vw_product_performance;
DROP VIEW IF EXISTS vw_monthly_kpis;

-- 1. Qualifying Order Line Items (Completed orders only, with return adjustment)
CREATE VIEW vw_qualifying_order_items AS
SELECT
    oi.order_item_id,
    oi.order_id,
    o.customer_id,
    c.customer_name,
    c.location,
    c.customer_segment,
    c.registration_date,
    o.order_date,
    strftime('%Y-%m', o.order_date) AS order_month,
    strftime('%Y', o.order_date)    AS order_year,
    o.payment_method,
    o.shipping_cost,
    oi.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    p.brand,
    oi.quantity,
    oi.unit_price,
    oi.discount,
    oi.total_sales AS gross_line_sales,
    COALESCE(r.return_quantity, 0) AS return_quantity,
    COALESCE(r.return_amount, 0.0) AS return_amount,
    oi.net_sales AS net_line_revenue
FROM order_items oi
INNER JOIN orders o    ON oi.order_id = o.order_id
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN products p  ON oi.product_id = p.product_id
LEFT JOIN returns r    ON oi.order_item_id = r.order_item_id
WHERE o.order_status = 'Completed';

-- 2. Qualifying Order Header Rollup
CREATE VIEW vw_qualifying_orders AS
SELECT
    o.order_id,
    o.customer_id,
    c.customer_segment,
    c.location,
    o.order_date,
    strftime('%Y-%m', o.order_date) AS order_month,
    o.payment_method,
    o.shipping_cost,
    COUNT(oi.order_item_id)         AS line_item_count,
    SUM(oi.quantity)                AS total_units,
    ROUND(SUM(oi.total_sales), 2)   AS order_gross_sales,
    ROUND(SUM(oi.net_sales), 2)     AS order_net_revenue,
    SUM(COALESCE(r.return_quantity, 0)) AS returned_units
FROM orders o
INNER JOIN customers c   ON o.customer_id = c.customer_id
INNER JOIN order_items oi ON o.order_id = oi.order_id
LEFT JOIN returns r      ON oi.order_item_id = r.order_item_id
WHERE o.order_status = 'Completed'
GROUP BY
    o.order_id, o.customer_id, c.customer_segment, c.location,
    o.order_date, o.payment_method, o.shipping_cost;

-- 3. Customer-Level Lifetime Summary (Reference snapshot date: 2025-12-31)
CREATE VIEW vw_customer_summary AS
WITH order_dates AS (
    SELECT
        customer_id,
        order_id,
        order_date,
        order_net_revenue,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS prev_order_date
    FROM vw_qualifying_orders
),
gaps AS (
    SELECT
        customer_id,
        AVG(julianday(order_date) - julianday(prev_order_date)) AS avg_days_between_orders
    FROM order_dates
    WHERE prev_order_date IS NOT NULL
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.customer_name,
    c.location,
    c.customer_segment,
    c.registration_date,
    COUNT(DISTINCT qo.order_id)               AS total_orders,
    SUM(qo.total_units)                       AS total_units,
    ROUND(SUM(qo.order_gross_sales), 2)       AS gross_clv,
    ROUND(SUM(qo.order_net_revenue), 2)       AS historical_clv,
    ROUND(AVG(qo.order_net_revenue), 2)       AS customer_aov,
    MIN(qo.order_date)                        AS first_purchase_date,
    MAX(qo.order_date)                        AS last_purchase_date,
    CAST(julianday('2025-12-31') - julianday(MAX(qo.order_date)) AS INTEGER) AS recency_days,
    ROUND(g.avg_days_between_orders, 1)       AS avg_days_between_orders,
    CASE WHEN COUNT(DISTINCT qo.order_id) >= 2 THEN 1 ELSE 0 END AS is_repeat_customer
FROM customers c
INNER JOIN vw_qualifying_orders qo ON c.customer_id = qo.customer_id
LEFT JOIN gaps g ON c.customer_id = g.customer_id
GROUP BY
    c.customer_id, c.customer_name, c.location,
    c.customer_segment, c.registration_date, g.avg_days_between_orders;

-- 4. Product Performance Summary
CREATE VIEW vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    p.brand,
    p.unit_price AS catalog_unit_price,
    COUNT(DISTINCT qoi.order_id)        AS qualifying_orders,
    SUM(qoi.quantity)                   AS units_sold,
    SUM(qoi.return_quantity)            AS units_returned,
    ROUND(SUM(qoi.gross_line_sales), 2) AS gross_sales,
    ROUND(SUM(qoi.return_amount), 2)    AS return_losses,
    ROUND(SUM(qoi.net_line_revenue), 2) AS net_revenue,
    ROUND(SUM(qoi.net_line_revenue) * 1.0 / NULLIF(SUM(qoi.quantity - qoi.return_quantity), 0), 2) AS avg_realized_price,
    ROUND(SUM(qoi.return_quantity) * 100.0 / NULLIF(SUM(qoi.quantity), 0), 2) AS unit_return_rate_pct
FROM products p
LEFT JOIN vw_qualifying_order_items qoi ON p.product_id = qoi.product_id
GROUP BY p.product_id, p.product_name, p.category, p.subcategory, p.brand, p.unit_price;

-- 5. Monthly KPI Summary View
CREATE VIEW vw_monthly_kpis AS
WITH first_orders AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM vw_qualifying_orders
    GROUP BY customer_id
)
SELECT
    qo.order_month,
    COUNT(DISTINCT qo.order_id)    AS total_orders,
    COUNT(DISTINCT qo.customer_id) AS active_customers,
    COUNT(DISTINCT CASE WHEN strftime('%Y-%m', fo.first_order_date) = qo.order_month THEN qo.customer_id END) AS new_customers,
    COUNT(DISTINCT CASE WHEN strftime('%Y-%m', fo.first_order_date) < qo.order_month THEN qo.customer_id END) AS returning_customers,
    SUM(qo.total_units)            AS total_units,
    ROUND(SUM(qo.order_net_revenue), 2) AS net_revenue,
    ROUND(SUM(qo.order_net_revenue) * 1.0 / COUNT(DISTINCT qo.order_id), 2) AS aov
FROM vw_qualifying_orders qo
INNER JOIN first_orders fo ON qo.customer_id = fo.customer_id
GROUP BY qo.order_month
ORDER BY qo.order_month;
