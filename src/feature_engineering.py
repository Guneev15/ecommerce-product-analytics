"""
Feature Engineering & Power BI Star Schema Exporter
---------------------------------------------------
Builds customer-level RFM/cohort features and exports a clean Star Schema
directory (`data/processed/powerbi_star_schema/`) ready for direct import
into Power BI Desktop, including a proper `dim_date` calendar table.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SQL_OUT_DIR = PROCESSED_DIR / "sql_outputs"
DB_PATH = PROCESSED_DIR / "ecommerce_analytics.db"
PBI_DIR = PROCESSED_DIR / "powerbi_star_schema"


def build_dim_date(start: str = "2024-01-01", end: str = "2025-12-31") -> pd.DataFrame:
    """Create a complete continuous calendar dimension table for Power BI time intelligence."""
    dates = pd.date_range(start, end, freq="D")
    return pd.DataFrame({
        "date_key": dates.strftime("%Y-%m-%d"),
        "date": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "quarter_num": dates.quarter,
        "year_quarter": dates.year.astype(str) + "-Q" + dates.quarter.astype(str),
        "month_num": dates.month,
        "month_name": dates.strftime("%b"),
        "month_full_name": dates.strftime("%B"),
        "year_month": dates.strftime("%Y-%m"),
        "week_of_year": dates.isocalendar().week.astype(int),
        "day_of_week_num": dates.dayofweek + 1,  # 1=Mon .. 7=Sun
        "day_of_week_name": dates.strftime("%A"),
        "is_weekend": (dates.dayofweek >= 5).astype(int),
    })


def main() -> None:
    PBI_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA temp_store = MEMORY;")

    try:
        # 1. Calendar dimension
        dim_date = build_dim_date()
        dim_date.to_csv(PBI_DIR / "dim_date.csv", index=False)

        # 2. Enriched Customer dimension (merges base customer attributes + RFM + cohort + CLV)
        rfm_df = pd.read_csv(SQL_OUT_DIR / "g2_rfm_customer_assignments.csv")
        cust_base = pd.read_sql_query("SELECT * FROM customers", conn)
        cust_summary = pd.read_sql_query(
            "SELECT customer_id, avg_days_between_orders, is_repeat_customer FROM vw_customer_summary",
            conn,
        )
        dim_customers = (
            cust_base
            .merge(
                rfm_df[[
                    "customer_id", "first_purchase_date", "last_purchase_date",
                    "recency_days", "frequency", "monetary",
                    "r_score", "f_score", "m_score", "rfm_cell", "rfm_segment",
                ]],
                on="customer_id",
                how="left",
            )
            .merge(cust_summary, on="customer_id", how="left")
        )
        dim_customers["cohort_month"] = pd.to_datetime(dim_customers["first_purchase_date"]).dt.strftime("%Y-%m")
        dim_customers["rfm_segment"] = dim_customers["rfm_segment"].fillna("No Qualifying Orders")
        dim_customers["is_repeat_customer"] = dim_customers["is_repeat_customer"].fillna(0).astype(int)
        dim_customers.to_csv(PBI_DIR / "dim_customers.csv", index=False)

        # 3. Product dimension
        dim_products = pd.read_sql_query("SELECT * FROM products", conn)
        dim_products.to_csv(PBI_DIR / "dim_products.csv", index=False)

        # 4. Fact Orders (enriched with new_vs_returning flag for Page 1)
        fact_orders = pd.read_sql_query(
            """
            WITH first_orders AS (
                SELECT customer_id, MIN(order_date) AS first_order_date
                FROM orders
                WHERE order_status = 'Completed'
                GROUP BY customer_id
            )
            SELECT
                o.*,
                CASE
                    WHEN o.order_status <> 'Completed' THEN 'Cancelled'
                    WHEN strftime('%Y-%m', o.order_date) = strftime('%Y-%m', fo.first_order_date) THEN 'New Customer'
                    ELSE 'Returning Customer'
                END AS customer_order_type
            FROM orders o
            LEFT JOIN first_orders fo ON o.customer_id = fo.customer_id
            """,
            conn,
        )
        fact_orders.to_csv(PBI_DIR / "fact_orders.csv", index=False)

        # 5. Fact Order Items & Fact Returns
        fact_order_items = pd.read_sql_query(
            """
            SELECT
                oi.*,
                o.order_date,
                o.customer_id,
                o.order_status
            FROM order_items oi
            INNER JOIN orders o ON oi.order_id = o.order_id
            """,
            conn,
        )
        fact_order_items.to_csv(PBI_DIR / "fact_order_items.csv", index=False)

        fact_returns = pd.read_sql_query("SELECT * FROM returns", conn)
        fact_returns.to_csv(PBI_DIR / "fact_returns.csv", index=False)

        # 6. Pre-aggregated Cohort Retention Matrix for Power BI Matrix heatmap
        cohort_matrix = pd.read_csv(SQL_OUT_DIR / "e1_monthly_cohort_retention_matrix.csv")
        cohort_matrix.to_csv(PBI_DIR / "fact_cohort_retention.csv", index=False)

        print(f"Power BI star schema exported to: {PBI_DIR}")
        for f in sorted(PBI_DIR.glob("*.csv")):
            print(f"  - {f.name}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
