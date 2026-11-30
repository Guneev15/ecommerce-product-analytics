"""
Cross-Platform Data & KPI Validation Engine (Phase 9)
---------------------------------------------------
Independently computes canonical KPIs directly from cleaned CSVs in Pandas
and compares every metric against the SQLite database views and exported SQL
analysis CSVs to guarantee zero discrepancy across Python and SQL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SQL_OUT_DIR = PROCESSED_DIR / "sql_outputs"
DB_PATH = PROCESSED_DIR / "ecommerce_analytics.db"


def compute_python_kpis() -> dict:
    """Compute canonical KPIs purely from normalized CSVs without SQL."""
    customers = pd.read_csv(PROCESSED_DIR / "customers.csv")
    products = pd.read_csv(PROCESSED_DIR / "products.csv")
    orders = pd.read_csv(PROCESSED_DIR / "orders.csv")
    order_items = pd.read_csv(PROCESSED_DIR / "order_items.csv")
    returns = pd.read_csv(PROCESSED_DIR / "returns.csv")

    qual_orders = orders[orders["order_status"] == "Completed"].copy()
    qual_items = order_items.merge(qual_orders[["order_id", "customer_id", "order_date"]], on="order_id", how="inner")

    total_net_revenue = round(float(qual_items["net_sales"].sum()), 2)
    gross_completed_sales = round(float(qual_items["total_sales"].sum()), 2)
    total_return_loss = round(float(returns["return_amount"].sum()), 2)
    total_qualifying_orders = int(qual_orders["order_id"].nunique())
    total_active_customers = int(qual_orders["customer_id"].nunique())
    aov = round(total_net_revenue / total_qualifying_orders, 2)
    avg_clv = round(total_net_revenue / total_active_customers, 2)

    cust_order_counts = qual_orders.groupby("customer_id")["order_id"].nunique()
    repeat_customers = int((cust_order_counts >= 2).sum())
    repeat_purchase_rate_pct = round(repeat_customers * 100.0 / total_active_customers, 2)

    cat_rev = (
        qual_items.merge(products[["product_id", "category"]], on="product_id", how="left")
        .groupby("category")["net_sales"]
        .sum()
        .round(2)
        .to_dict()
    )

    return {
        "customers_table_rows": len(customers),
        "products_table_rows": len(products),
        "orders_table_rows": len(orders),
        "order_items_table_rows": len(order_items),
        "returns_table_rows": len(returns),
        "total_net_revenue": total_net_revenue,
        "gross_completed_sales": gross_completed_sales,
        "total_return_loss": total_return_loss,
        "total_qualifying_orders": total_qualifying_orders,
        "total_active_customers": total_active_customers,
        "average_order_value": aov,
        "avg_historical_clv": avg_clv,
        "repeat_customers": repeat_customers,
        "repeat_purchase_rate_pct": repeat_purchase_rate_pct,
        "category_net_revenue": cat_rev,
    }


def validate_against_sql() -> list[str]:
    """Compare Pandas KPIs against SQLite query exports and report any discrepancies."""
    py = compute_python_kpis()
    a1 = pd.read_csv(SQL_OUT_DIR / "a1_overall_business_kpis.csv").iloc[0]
    d1 = pd.read_csv(SQL_OUT_DIR / "d1_repeat_purchase_overview.csv").iloc[0]
    f1 = pd.read_csv(SQL_OUT_DIR / "f1_category_performance_scorecard.csv")
    g1 = pd.read_csv(SQL_OUT_DIR / "g1_rfm_segment_summary.csv")

    checks = [
        ("Total Net Revenue", py["total_net_revenue"], float(a1["total_net_revenue"]), 0.02),
        ("Gross Completed Sales", py["gross_completed_sales"], float(a1["gross_completed_sales"]), 0.02),
        ("Total Return Loss", py["total_return_loss"], float(a1["total_return_loss"]), 0.02),
        ("Total Qualifying Orders", py["total_qualifying_orders"], int(a1["total_qualifying_orders"]), 0),
        ("Total Active Customers", py["total_active_customers"], int(a1["total_active_customers"]), 0),
        ("Average Order Value", py["average_order_value"], float(a1["average_order_value"]), 0.01),
        ("Avg Historical CLV", py["avg_historical_clv"], float(a1["revenue_per_customer"]), 0.01),
        ("Repeat Customers", py["repeat_customers"], int(d1["repeat_customers"]), 0),
        ("Repeat Purchase Rate %", py["repeat_purchase_rate_pct"], float(d1["repeat_purchase_rate_pct"]), 0.01),
        ("RFM Total Customer Coverage", py["total_active_customers"], int(g1["customer_count"].sum()), 0),
        ("RFM Total Revenue Reconciliation", py["total_net_revenue"], round(float(g1["total_net_revenue"].sum()), 2), 0.05),
    ]

    failures = []
    print("=== CROSS-PLATFORM VALIDATION (PYTHON vs. SQL) ===")
    for label, py_val, sql_val, tol in checks:
        diff = abs(py_val - sql_val)
        status = "PASS" if diff <= tol else "FAIL"
        print(f"[{status}] {label:32s} | Python={py_val:,.2f} | SQL={sql_val:,.2f} | Diff={diff:.4f}")
        if status == "FAIL":
            failures.append(f"{label}: Python={py_val} vs SQL={sql_val}")

    # Category reconciliation
    for row in f1.itertuples(index=False):
        py_cat = py["category_net_revenue"][row.category]
        diff = abs(py_cat - float(row.net_revenue))
        if diff > 0.02:
            failures.append(f"Category {row.category}: Python={py_cat} vs SQL={row.net_revenue}")

    # SQLite Foreign Key Integrity
    conn = sqlite3.connect(DB_PATH)
    fk_err = conn.execute("PRAGMA foreign_key_check;").fetchall()
    conn.close()
    if fk_err:
        failures.append(f"Foreign key violations: {fk_err}")

    if failures:
        raise AssertionError("Validation failures:\n" + "\n".join(failures))
    print("All cross-platform Python vs. SQL checks PASSED.")
    return []


if __name__ == "__main__":
    validate_against_sql()
