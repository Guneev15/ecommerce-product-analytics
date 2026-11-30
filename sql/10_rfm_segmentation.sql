-- ============================================================================
-- 10_rfm_segmentation.sql
-- Module Covered:
--   MODULE G — Customer Segmentation Using RFM
-- Reference Snapshot Date: 2025-12-31
-- Scoring Method:
--   R_score: NTILE(5) ordered by recency_days DESC (5 = most recent buyer)
--   F_score: NTILE(5) ordered by total_orders ASC, historical_clv ASC (5 = highest frequency)
--   M_score: NTILE(5) ordered by historical_clv ASC (5 = highest net revenue)
-- ============================================================================

-- @query: g1_rfm_segment_summary
WITH rfm_scores AS (
    SELECT
        customer_id,
        customer_name,
        customer_segment,
        location,
        recency_days,
        total_orders AS frequency,
        historical_clv AS monetary,
        NTILE(5) OVER (ORDER BY recency_days DESC, historical_clv ASC, customer_id ASC) AS r_score,
        NTILE(5) OVER (ORDER BY total_orders ASC, historical_clv ASC, customer_id ASC) AS f_score,
        NTILE(5) OVER (ORDER BY historical_clv ASC, total_orders ASC, customer_id ASC) AS m_score
    FROM vw_customer_summary
),
rfm_segmented AS (
    SELECT
        *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New & Promising'
            WHEN r_score = 3 AND f_score <= 2 THEN 'Need Attention'
            WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score >= 2 THEN 'Hibernating'
            ELSE 'Lost Customers'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*)                            AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(monetary), 2)             AS total_net_revenue,
    ROUND(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(recency_days), 1)         AS avg_recency_days,
    ROUND(AVG(frequency), 2)            AS avg_frequency_orders,
    ROUND(AVG(monetary), 2)             AS avg_monetary_clv
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_net_revenue DESC;

-- @query: g2_rfm_customer_assignments
WITH rfm_scores AS (
    SELECT
        customer_id,
        customer_name,
        customer_segment,
        location,
        recency_days,
        total_orders AS frequency,
        historical_clv AS monetary,
        first_purchase_date,
        last_purchase_date,
        NTILE(5) OVER (ORDER BY recency_days DESC, historical_clv ASC, customer_id ASC) AS r_score,
        NTILE(5) OVER (ORDER BY total_orders ASC, historical_clv ASC, customer_id ASC) AS f_score,
        NTILE(5) OVER (ORDER BY historical_clv ASC, total_orders ASC, customer_id ASC) AS m_score
    FROM vw_customer_summary
)
SELECT
    customer_id,
    customer_name,
    customer_segment,
    location,
    first_purchase_date,
    last_purchase_date,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score || f_score || m_score) AS rfm_cell,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'New & Promising'
        WHEN r_score = 3 AND f_score <= 2 THEN 'Need Attention'
        WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score >= 2 THEN 'Hibernating'
        ELSE 'Lost Customers'
    END AS rfm_segment
FROM rfm_scores;

-- @query: g3_top_at_risk_winback_targets
WITH rfm_scores AS (
    SELECT
        customer_id,
        customer_name,
        customer_segment,
        location,
        recency_days,
        total_orders AS frequency,
        historical_clv AS monetary,
        last_purchase_date,
        NTILE(5) OVER (ORDER BY recency_days DESC, historical_clv ASC, customer_id ASC) AS r_score,
        NTILE(5) OVER (ORDER BY total_orders ASC, historical_clv ASC, customer_id ASC) AS f_score,
        NTILE(5) OVER (ORDER BY historical_clv ASC, total_orders ASC, customer_id ASC) AS m_score
    FROM vw_customer_summary
)
SELECT
    customer_id,
    customer_name,
    customer_segment,
    location,
    last_purchase_date,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score
FROM rfm_scores
WHERE r_score <= 2 AND f_score >= 3 AND m_score >= 3
ORDER BY monetary DESC
LIMIT 25;
