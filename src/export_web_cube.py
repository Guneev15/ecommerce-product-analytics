"""
Exports a compact, exact pre-aggregated JSON cube (`docs/dashboard_data.json`)
from `data/processed/ecommerce_analytics.db` so the GitHub Pages interactive
dashboard supports true Power BI-style multi-dimensional cross-filtering
(Year x Category x Segment) across KPIs, charts, and tables.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "processed" / "ecommerce_analytics.db"
SQL_OUT = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
OUT_JSON = PROJECT_ROOT / "docs" / "dashboard_data.json"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA temp_store = MEMORY;")

    # 1. Fact cube at (order_month, category, customer_segment, customer_order_type) grain
    cube_sql = """
    WITH first_orders AS (
        SELECT customer_id, MIN(order_date) AS first_order_date
        FROM vw_qualifying_orders
        GROUP BY customer_id
    )
    SELECT
        qoi.order_month,
        qoi.order_year,
        qoi.category,
        qoi.customer_segment,
        CASE WHEN strftime('%Y-%m', fo.first_order_date) = qoi.order_month THEN 'New' ELSE 'Returning' END AS cust_type,
        COUNT(DISTINCT qoi.order_id) AS orders,
        COUNT(DISTINCT qoi.customer_id) AS customers,
        SUM(qoi.quantity) AS units_ordered,
        SUM(qoi.return_quantity) AS units_returned,
        ROUND(SUM(qoi.gross_line_sales), 2) AS gross_sales,
        ROUND(SUM(qoi.return_amount), 2) AS return_loss,
        ROUND(SUM(qoi.net_line_revenue), 2) AS net_revenue
    FROM vw_qualifying_order_items qoi
    INNER JOIN first_orders fo ON qoi.customer_id = fo.customer_id
    GROUP BY qoi.order_month, qoi.order_year, qoi.category, qoi.customer_segment, cust_type
    ORDER BY qoi.order_month, qoi.category, qoi.customer_segment;
    """
    cube_df = pd.read_sql_query(cube_sql, conn)

    monthly_orders_sql = """
    SELECT
        qo.order_month,
        strftime('%Y', qo.order_date) AS order_year,
        qo.customer_segment,
        COUNT(DISTINCT qo.order_id) AS orders
    FROM vw_qualifying_orders qo
    GROUP BY qo.order_month, order_year, qo.customer_segment
    ORDER BY qo.order_month, qo.customer_segment;
    """
    mo_df = pd.read_sql_query(monthly_orders_sql, conn)

    # Exact distinct customer & order totals per (year, category, segment) slice for accurate KPI cards
    slice_totals_sql = """
    SELECT
        qoi.order_year AS yr,
        qoi.category AS cat,
        qoi.customer_segment AS seg,
        COUNT(DISTINCT qoi.order_id) AS orders,
        COUNT(DISTINCT qoi.customer_id) AS customers
    FROM vw_qualifying_order_items qoi
    GROUP BY qoi.order_year, qoi.category, qoi.customer_segment;
    """
    # Also exact global & year-level distinct totals (since customers/orders span categories)
    global_distincts_sql = """
    SELECT
        'ALL' AS yr, 'ALL' AS cat, 'ALL' AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_orders
    UNION ALL
    SELECT
        strftime('%Y', order_date) AS yr, 'ALL' AS cat, 'ALL' AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_orders
    GROUP BY yr
    UNION ALL
    SELECT
        'ALL' AS yr, 'ALL' AS cat, customer_segment AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_orders
    GROUP BY customer_segment
    UNION ALL
    SELECT
        strftime('%Y', order_date) AS yr, 'ALL' AS cat, customer_segment AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_orders
    GROUP BY yr, customer_segment
    UNION ALL
    SELECT
        'ALL' AS yr, category AS cat, 'ALL' AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_order_items
    GROUP BY category
    UNION ALL
    SELECT
        order_year AS yr, category AS cat, 'ALL' AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_order_items
    GROUP BY order_year, category
    UNION ALL
    SELECT
        'ALL' AS yr, category AS cat, customer_segment AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_order_items
    GROUP BY category, customer_segment
    UNION ALL
    SELECT
        order_year AS yr, category AS cat, customer_segment AS seg,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_id) AS customers
    FROM vw_qualifying_order_items
    GROUP BY order_year, category, customer_segment;
    """
    distinct_df = pd.read_sql_query(global_distincts_sql, conn)
    distinct_map = {
        f"{r.yr}|{r.cat}|{r.seg}": [int(r.orders), int(r.customers)]
        for r in distinct_df.itertuples(index=False)
    }

    # 2. Top products by (year, category, segment) -> top 10 per category or global
    prod_sql = """
    SELECT
        qoi.order_year AS yr,
        qoi.category,
        qoi.subcategory,
        qoi.product_name,
        SUM(qoi.quantity - qoi.return_quantity) AS net_units,
        ROUND(SUM(qoi.net_line_revenue), 2) AS net_revenue,
        ROUND(SUM(qoi.return_quantity) * 100.0 / NULLIF(SUM(qoi.quantity), 0), 2) AS ret_pct
    FROM vw_qualifying_order_items qoi
    GROUP BY qoi.order_year, qoi.category, qoi.subcategory, qoi.product_name
    ORDER BY net_revenue DESC;
    """
    prod_df = pd.read_sql_query(prod_sql, conn)

    # 3. Sampled 1,200 RFM points for interactive scatter plot + top 50 At-Risk/Champ table
    rfm_all = pd.read_csv(SQL_OUT / "g2_rfm_customer_assignments.csv")
    rfm_sample = rfm_all.sample(n=min(1200, len(rfm_all)), random_state=42)[
        ["customer_id", "customer_name", "customer_segment", "rfm_segment", "recency_days", "frequency", "monetary"]
    ].copy()
    rfm_sample["monetary"] = rfm_sample["monetary"].round(2)

    top_customers = rfm_all.sort_values("monetary", ascending=False).head(60)[
        ["customer_id", "customer_name", "customer_segment", "location", "rfm_segment", "recency_days", "frequency", "monetary"]
    ].copy()
    top_customers["monetary"] = top_customers["monetary"].round(2)

    at_risk_top = rfm_all[rfm_all["rfm_segment"] == "At Risk"].sort_values("monetary", ascending=False).head(40)[
        ["customer_id", "customer_name", "customer_segment", "location", "last_purchase_date", "recency_days", "frequency", "monetary"]
    ].copy()
    at_risk_top["monetary"] = at_risk_top["monetary"].round(2)

    conn.close()

    payload = {
        "cube": [
            [
                r.order_month, str(r.order_year), r.category, r.customer_segment,
                r.cust_type, int(r.orders), int(r.units_ordered), int(r.units_returned),
                float(r.gross_sales), float(r.return_loss), float(r.net_revenue),
            ]
            for r in cube_df.itertuples(index=False)
        ],
        "monthlyOrders": [
            [r.order_month, str(r.order_year), r.customer_segment, int(r.orders)]
            for r in mo_df.itertuples(index=False)
        ],
        "distincts": distinct_map,
        "products": [
            [str(r.yr), r.category, r.subcategory, r.product_name, int(r.net_units), float(r.net_revenue), float(r.ret_pct or 0)]
            for r in prod_df.itertuples(index=False)
        ],
        "subcategories": pd.read_csv(SQL_OUT / "f2_subcategory_performance.csv")[
            ["category", "subcategory", "net_units_sold", "net_revenue", "unit_return_rate_pct"]
        ].to_dict(orient="records"),
        "categoryScorecard": pd.read_csv(SQL_OUT / "f1_category_performance_scorecard.csv").merge(
            pd.read_csv(SQL_OUT / "d3_repeat_purchase_rate_by_category.csv")[["category", "within_category_repeat_rate_pct", "overall_repeat_rate_after_first_cat_pct"]],
            on="category",
        ).to_dict(orient="records"),
        "dow": pd.read_csv(SQL_OUT / "h2_revenue_by_day_of_week.csv").to_dict(orient="records"),
        "segments": pd.read_csv(SQL_OUT / "c2_clv_by_customer_segment.csv").merge(
            pd.read_csv(SQL_OUT / "d2_repeat_purchase_by_segment.csv")[["customer_segment", "repeat_purchase_rate_pct", "avg_days_between_purchases"]],
            on="customer_segment",
        ).to_dict(orient="records"),
        "deciles": pd.read_csv(SQL_OUT / "c4_clv_decile_pareto.csv").sort_values("clv_decile", ascending=False).to_dict(orient="records"),
        "orderBuckets": pd.read_csv(SQL_OUT / "b1_customer_order_distribution.csv").to_dict(orient="records"),
        "cohortMatrix": pd.read_csv(SQL_OUT / "e1_monthly_cohort_retention_matrix.csv").query("month_number <= 12")[
            ["cohort_month", "cohort_size", "month_number", "active_customers", "retention_rate_pct"]
        ].to_dict(orient="records"),
        "cohortCurve": pd.read_csv(SQL_OUT / "e2_cohort_retention_summary_curve.csv").to_dict(orient="records"),
        "acqRetention": pd.read_csv(SQL_OUT / "e3_retention_by_acquisition_category.csv").to_dict(orient="records"),
        "returnReasons": pd.read_csv(SQL_OUT / "i4_return_reasons_breakdown.csv").to_dict(orient="records"),
        "rfmSummary": pd.read_csv(SQL_OUT / "g1_rfm_segment_summary.csv").to_dict(orient="records"),
        "rfmScatter": rfm_sample.values.tolist(),
        "topCustomers": top_customers.to_dict(orient="records"),
        "atRiskTargets": at_risk_top.to_dict(orient="records"),
    }

    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    size_kb = OUT_JSON.stat().st_size / 1024
    print(f"Exported compact cube: {OUT_JSON} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
