"""
Data Cleaning & Preprocessing Pipeline (Phase 3)
----------------------------------------------
Assesses raw data quality, standardizes fields, resolves missing values and
duplicates, separates corrupt records from legitimate high-value B2B orders,
enforces business logic, exports normalized relational tables, and generates
reproducible before-and-after quality reports.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "ecommerce_raw.csv"
CATALOG_PATH = PROJECT_ROOT / "data" / "raw" / "product_catalog_reference.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.md"

CANONICAL_CATEGORIES = {
    "electronics": "Electronics",
    "home & kitchen": "Home & Kitchen",
    "apparel & footwear": "Apparel & Footwear",
    "beauty & personal care": "Beauty & Personal Care",
    "sports & outdoors": "Sports & Outdoors",
    "books & media": "Books & Media",
}

CANONICAL_PAYMENTS = {
    "credit card": "Credit Card",
    "debit card": "Debit Card",
    "paypal": "PayPal",
    "apple pay": "Apple Pay",
    "gift card": "Gift Card",
}


def profile_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Compute missing value counts and percentages for every column."""
    miss_cnt = df.isna().sum()
    miss_pct = (miss_cnt / len(df) * 100).round(4)
    return pd.DataFrame({
        "column": miss_cnt.index,
        "missing_count": miss_cnt.values,
        "missing_pct": miss_pct.values,
    })


def clean_dataset(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Run all deterministic cleaning stages and collect audit metrics."""
    df = raw_df.copy()
    audit: dict = {
        "raw_rows": int(len(df)),
        "raw_unique_orders": int(df["order_id"].nunique()),
        "raw_unique_customers": int(df["customer_id"].nunique()),
        "raw_missing_profile": profile_missing(df),
    }

    # 1. Exact duplicate removal
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    audit["exact_duplicates_removed"] = exact_dups

    # Check duplicate order_item_id after exact deduplication
    dup_item_ids = int(df["order_item_id"].duplicated().sum())
    if dup_item_ids > 0:
        df = df.drop_duplicates(subset=["order_item_id"], keep="first").reset_index(drop=True)
    audit["duplicate_order_item_ids_removed"] = dup_item_ids

    # 2. Parse numeric/currency fields & data types
    raw_str_prices = int(df["unit_price"].astype(str).str.contains(r"[\$,]", regex=True).sum())
    df["unit_price"] = (
        df["unit_price"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")
    df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0)
    df["total_sales"] = pd.to_numeric(df["total_sales"], errors="coerce")
    df["shipping_cost"] = pd.to_numeric(df["shipping_cost"], errors="coerce").fillna(0.0)
    df["return_quantity"] = pd.to_numeric(df["return_quantity"], errors="coerce").fillna(0).astype(int)
    audit["string_currency_prices_parsed"] = raw_str_prices

    # Parse dates
    for date_col in ["order_date", "customer_registration_date", "shipping_date", "return_date"]:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

    # 3. Text standardization (strip whitespace + canonicalize categorical values)
    str_cols = [
        "order_item_id", "order_id", "order_status", "customer_id", "customer_name",
        "customer_location", "customer_segment", "product_id", "product_name",
        "category", "subcategory", "brand", "payment_method", "delivery_status",
        "return_status", "return_reason",
    ]
    for col in str_cols:
        mask = df[col].notna()
        df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()

    cat_before = df["category"].copy()
    df["category"] = df["category"].str.lower().map(CANONICAL_CATEGORIES).fillna(df["category"])
    audit["categories_standardized"] = int((cat_before != df["category"]).sum())

    pay_before = df["payment_method"].copy()
    pay_mask = df["payment_method"].notna()
    df.loc[pay_mask, "payment_method"] = (
        df.loc[pay_mask, "payment_method"]
        .str.lower()
        .map(CANONICAL_PAYMENTS)
        .fillna(df.loc[pay_mask, "payment_method"])
    )
    audit["payment_methods_standardized"] = int((pay_before.fillna("") != df["payment_method"].fillna("")).sum())

    # 4. Outlier & Corrupt Record Handling (Quarantine invalid quantity <= 0 or unit_price <= 0)
    invalid_mask = (
        df["quantity"].isna()
        | (df["quantity"] <= 0)
        | df["unit_price"].isna()
        | (df["unit_price"] <= 0)
    )
    quarantined_df = df.loc[invalid_mask].copy()
    quarantined_df["quarantine_reason"] = np.where(
        quarantined_df["quantity"].isna() | (quarantined_df["quantity"] <= 0),
        "Non-positive or missing quantity",
        "Non-positive or missing unit_price",
    )
    df = df.loc[~invalid_mask].copy().reset_index(drop=True)
    df["quantity"] = df["quantity"].astype(int)
    audit["quarantined_corrupt_rows"] = int(len(quarantined_df))

    # Profile legitimate high-value outliers retained (Corporate bulk or high-ticket Electronics)
    q99_sales = float(df["total_sales"].quantile(0.99))
    legit_high_value = df[df["total_sales"] > q99_sales]
    audit["p99_line_sales_threshold"] = round(q99_sales, 2)
    audit["retained_high_value_rows_above_p99"] = int(len(legit_high_value))

    # 5. Missing Value Imputation
    # 5a. customer_location: backfill from other records of same customer_id, else 'Unknown'
    cust_loc_map = (
        df.dropna(subset=["customer_location"])
        .drop_duplicates("customer_id")
        .set_index("customer_id")["customer_location"]
    )
    miss_loc_mask = df["customer_location"].isna()
    audit["missing_location_before_impute"] = int(miss_loc_mask.sum())
    df.loc[miss_loc_mask, "customer_location"] = (
        df.loc[miss_loc_mask, "customer_id"].map(cust_loc_map).fillna("Unknown")
    )

    # 5b. payment_method: backfill from same order_id, else customer's modal payment, else 'Unknown'
    order_pay_map = (
        df.dropna(subset=["payment_method"])
        .drop_duplicates("order_id")
        .set_index("order_id")["payment_method"]
    )
    cust_pay_map = (
        df.dropna(subset=["payment_method"])
        .groupby("customer_id")["payment_method"]
        .agg(lambda s: s.mode().iloc[0])
    )
    miss_pay_mask = df["payment_method"].isna()
    audit["missing_payment_before_impute"] = int(miss_pay_mask.sum())
    df.loc[miss_pay_mask, "payment_method"] = (
        df.loc[miss_pay_mask, "order_id"]
        .map(order_pay_map)
        .fillna(df.loc[miss_pay_mask, "customer_id"].map(cust_pay_map))
        .fillna("Unknown")
    )

    # 5c. shipping_date on Completed orders (missing or < order_date) -> order_date + median lag (2 days)
    valid_ship = df[(df["order_status"] == "Completed") & df["shipping_date"].notna() & (df["shipping_date"] >= df["order_date"])]
    median_lag_days = int((valid_ship["shipping_date"] - valid_ship["order_date"]).dt.days.median())
    audit["median_shipping_lag_days"] = median_lag_days

    comp_missing_ship = (df["order_status"] == "Completed") & df["shipping_date"].isna()
    comp_invalid_ship = (df["order_status"] == "Completed") & df["shipping_date"].notna() & (df["shipping_date"] < df["order_date"])
    audit["missing_shipping_date_repaired"] = int(comp_missing_ship.sum())
    audit["invalid_shipping_before_order_repaired"] = int(comp_invalid_ship.sum())

    fix_ship_mask = comp_missing_ship | comp_invalid_ship
    df.loc[fix_ship_mask, "shipping_date"] = df.loc[fix_ship_mask, "order_date"] + pd.Timedelta(days=median_lag_days)

    # Ensure Cancelled orders have null shipping_date and 0 returns
    canc_mask = df["order_status"] == "Cancelled"
    df.loc[canc_mask, "shipping_date"] = pd.NaT
    df.loc[canc_mask, "return_quantity"] = 0
    df.loc[canc_mask, "return_status"] = "No Return"
    df.loc[canc_mask, "return_date"] = pd.NaT
    df.loc[canc_mask, "return_reason"] = None

    # 6. Business Logic Validation: Recalculate total_sales & return metrics
    expected_total = (df["quantity"] * df["unit_price"] * (1.0 - df["discount"])).round(2)
    mismatch_mask = (df["total_sales"] - expected_total).abs() > 0.01
    audit["recalculated_total_sales_rows"] = int(mismatch_mask.sum())
    df["total_sales"] = expected_total

    # Cap return_quantity at quantity if ever exceeded and compute return_amount & net_sales
    df["return_quantity"] = np.minimum(df["return_quantity"], df["quantity"])
    df["return_amount"] = (df["return_quantity"] * df["unit_price"] * (1.0 - df["discount"])).round(2)
    df["net_sales"] = np.where(
        df["order_status"] == "Completed",
        (df["total_sales"] - df["return_amount"]).round(2),
        0.00,
    )

    # Sort deterministically by order_date, order_id, order_item_id
    df = df.sort_values(["order_date", "order_id", "order_item_id"]).reset_index(drop=True)

    audit["clean_rows"] = int(len(df))
    audit["clean_unique_orders"] = int(df["order_id"].nunique())
    audit["clean_unique_customers"] = int(df["customer_id"].nunique())
    audit["clean_unique_products"] = int(df["product_id"].nunique())
    audit["clean_missing_profile"] = profile_missing(df)
    audit["gross_completed_sales"] = float(df.loc[df["order_status"] == "Completed", "total_sales"].sum().round(2))
    audit["return_deductions"] = float(df.loc[df["order_status"] == "Completed", "return_amount"].sum().round(2))
    audit["net_qualifying_revenue"] = float(df["net_sales"].sum().round(2))

    return df, quarantined_df, audit


def export_normalized_tables(clean_df: pd.DataFrame, catalog_path: Path, out_dir: Path) -> dict[str, int]:
    """Split cleaned transactional table into normalized 3NF relational tables."""
    # 1. customers
    customers = (
        clean_df[["customer_id", "customer_name", "customer_location", "customer_registration_date", "customer_segment"]]
        .drop_duplicates(subset=["customer_id"], keep="first")
        .rename(columns={
            "customer_location": "location",
            "customer_registration_date": "registration_date",
        })
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    customers["registration_date"] = customers["registration_date"].dt.strftime("%Y-%m-%d")

    # 2. products (merge authoritative catalog price so master price is clean)
    catalog_ref = pd.read_csv(catalog_path)
    products = (
        clean_df[["product_id", "product_name", "category", "subcategory", "brand"]]
        .drop_duplicates(subset=["product_id"], keep="first")
        .merge(catalog_ref[["product_id", "catalog_unit_price"]], on="product_id", how="left")
        .rename(columns={"catalog_unit_price": "unit_price"})
        .sort_values("product_id")
        .reset_index(drop=True)
    )

    # 3. orders
    orders = (
        clean_df[[
            "order_id", "customer_id", "order_date", "order_status",
            "payment_method", "shipping_cost", "shipping_date", "delivery_status",
        ]]
        .drop_duplicates(subset=["order_id"], keep="first")
        .sort_values(["order_date", "order_id"])
        .reset_index(drop=True)
    )
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
    orders["shipping_date"] = orders["shipping_date"].dt.strftime("%Y-%m-%d")

    # 4. order_items
    order_items = (
        clean_df[[
            "order_item_id", "order_id", "product_id", "quantity",
            "unit_price", "discount", "total_sales", "net_sales",
        ]]
        .sort_values(["order_id", "order_item_id"])
        .reset_index(drop=True)
    )

    # 5. returns
    returns_raw = clean_df[clean_df["return_quantity"] > 0].copy()
    returns_raw = returns_raw.sort_values(["return_date", "order_item_id"]).reset_index(drop=True)
    returns = pd.DataFrame({
        "return_id": [f"RET-{100001 + i}" for i in range(len(returns_raw))],
        "order_id": returns_raw["order_id"].values,
        "order_item_id": returns_raw["order_item_id"].values,
        "product_id": returns_raw["product_id"].values,
        "return_quantity": returns_raw["return_quantity"].values,
        "return_amount": returns_raw["return_amount"].values,
        "return_status": returns_raw["return_status"].values,
        "return_date": returns_raw["return_date"].dt.strftime("%Y-%m-%d").values,
        "return_reason": returns_raw["return_reason"].values,
    })

    customers.to_csv(out_dir / "customers.csv", index=False)
    products.to_csv(out_dir / "products.csv", index=False)
    orders.to_csv(out_dir / "orders.csv", index=False)
    order_items.to_csv(out_dir / "order_items.csv", index=False)
    returns.to_csv(out_dir / "returns.csv", index=False)

    return {
        "customers": len(customers),
        "products": len(products),
        "orders": len(orders),
        "order_items": len(order_items),
        "returns": len(returns),
    }


def write_quality_reports(audit: dict, table_counts: dict[str, int], out_dir: Path, report_path: Path) -> None:
    """Emit cleaning_summary.csv and markdown data_quality_report.md."""
    summary_rows = [
        ("Raw row count", audit["raw_rows"], "Initial ingested records from data/raw/ecommerce_raw.csv"),
        ("Exact duplicates removed", audit["exact_duplicates_removed"], "Full-row duplicates dropped"),
        ("Duplicate order_item_id removed", audit["duplicate_order_item_ids_removed"], "Key-level duplicate line items dropped"),
        ("String currency prices parsed", audit["string_currency_prices_parsed"], "Stripped '$' and commas from unit_price"),
        ("Categories standardized", audit["categories_standardized"], "Trimmed whitespace & applied Title Case"),
        ("Payment methods standardized", audit["payment_methods_standardized"], "Trimmed whitespace & applied canonical labels"),
        ("Corrupt rows quarantined", audit["quarantined_corrupt_rows"], "Removed non-positive quantity or unit_price records"),
        ("Missing customer_location imputed", audit["missing_location_before_impute"], "Backfilled via customer_id, fallback 'Unknown'"),
        ("Missing payment_method imputed", audit["missing_payment_before_impute"], "Backfilled via order_id / customer mode"),
        ("Missing shipping_date repaired", audit["missing_shipping_date_repaired"], f"Completed orders imputed with order_date + {audit['median_shipping_lag_days']}d"),
        ("Invalid shipping_date < order_date fixed", audit["invalid_shipping_before_order_repaired"], f"Completed orders reset to order_date + {audit['median_shipping_lag_days']}d"),
        ("Recalculated total_sales mismatches", audit["recalculated_total_sales_rows"], "Recomputed round(quantity * unit_price * (1 - discount), 2)"),
        ("Retained legitimate P99+ outliers", audit["retained_high_value_rows_above_p99"], f"Valid high-ticket / Corporate orders > ${audit['p99_line_sales_threshold']}"),
        ("Clean row count", audit["clean_rows"], "Final validated order line items"),
        ("Clean unique orders", audit["clean_unique_orders"], "Distinct order_id values"),
        ("Clean unique customers", audit["clean_unique_customers"], "Distinct customer_id values"),
        ("Clean unique products", audit["clean_unique_products"], "Distinct product_id values"),
    ]
    summary_df = pd.DataFrame(summary_rows, columns=["metric", "value", "notes"])
    summary_df.to_csv(out_dir / "cleaning_summary.csv", index=False)

    raw_miss = audit["raw_missing_profile"]
    clean_miss = audit["clean_missing_profile"]
    merged_miss = raw_miss.merge(clean_miss, on="column", suffixes=("_before", "_after"))

    miss_table_lines = [
        "| Column | Missing Before | % Before | Missing After | % After | Disposition |",
        "|---|---:|---:|---:|---:|---|",
    ]
    dispositions = {
        "customer_location": "Backfilled by customer_id / 'Unknown'",
        "payment_method": "Backfilled by order_id / customer mode",
        "shipping_date": "Imputed for Completed; retained NULL for Cancelled",
        "return_date": "Retained NULL for non-returned items",
        "return_reason": "Retained NULL for non-returned items",
    }
    for row in merged_miss.itertuples(index=False):
        if row.missing_count_before > 0 or row.missing_count_after > 0:
            disp = dispositions.get(row.column, "Validated non-null")
            miss_table_lines.append(
                f"| `{row.column}` | {row.missing_count_before:,} | {row.missing_pct_before:.3f}% | "
                f"{row.missing_count_after:,} | {row.missing_pct_after:.3f}% | {disp} |"
            )

    report_text = f"""# Data Quality & Cleaning Report (Phase 3)

## 1. Executive Summary

- **Source File**: `data/raw/ecommerce_raw.csv`
- **Raw Records**: `{audit['raw_rows']:,}`
- **Clean Records**: `{audit['clean_rows']:,}` (`{audit['raw_rows'] - audit['clean_rows']:,}` rows removed: `{audit['exact_duplicates_removed']:,}` exact duplicates + `{audit['quarantined_corrupt_rows']:,}` corrupt quantity/price records)
- **Normalized Output Tables**:
  - `customers.csv`: `{table_counts['customers']:,}` rows
  - `products.csv`: `{table_counts['products']:,}` rows
  - `orders.csv`: `{table_counts['orders']:,}` rows
  - `order_items.csv`: `{table_counts['order_items']:,}` rows
  - `returns.csv`: `{table_counts['returns']:,}` rows

---

## 2. Before & After Cleaning Metrics

| Check / Transformation | Count | Resolution Applied |
|---|---:|---|
| Exact duplicate rows removed | {audit['exact_duplicates_removed']:,} | Dropped exact duplicates while preserving legitimate multi-item orders |
| String currency values parsed | {audit['string_currency_prices_parsed']:,} | Stripped `$` and `,` symbols and cast `unit_price` to numeric |
| Category text standardized | {audit['categories_standardized']:,} | Trimmed whitespace and mapped to canonical category names |
| Payment method standardized | {audit['payment_methods_standardized']:,} | Trimmed whitespace and mapped to canonical tender names |
| Corrupt rows quarantined | {audit['quarantined_corrupt_rows']:,} | Isolated `quantity <= 0` or `unit_price <= 0` into `quarantined_invalid_rows.csv` |
| `total_sales` mismatches fixed | {audit['recalculated_total_sales_rows']:,} | Recomputed `ROUND(quantity * unit_price * (1 - discount), 2)` |
| Missing `shipping_date` (Completed) | {audit['missing_shipping_date_repaired']:,} | Imputed with `order_date + {audit['median_shipping_lag_days']} days` |
| Invalid `shipping_date < order_date` | {audit['invalid_shipping_before_order_repaired']:,} | Corrected to `order_date + {audit['median_shipping_lag_days']} days` |
| Retained high-value P99+ items | {audit['retained_high_value_rows_above_p99']:,} | Legitimate B2B/Corporate & high-ticket items (`> ${audit['p99_line_sales_threshold']:,.2f}`) retained |

---

## 3. Missing Value Assessment (Before vs. After)

{chr(10).join(miss_table_lines)}

---

## 4. Business Logic & Revenue Reconciliation

- **Gross Completed Line Sales**: `${audit['gross_completed_sales']:,.2f}`
- **Return Deductions (Completed Orders)**: `${audit['return_deductions']:,.2f}`
- **Net Qualifying Revenue**: `${audit['net_qualifying_revenue']:,.2f}`
- **Cancelled Order Handling**: Cancelled orders (`order_status = 'Cancelled'`) contribute `$0.00` to `net_sales`, have `NULL` `shipping_date`, and are excluded from qualifying order, CLV, and retention counts.
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_text, encoding="utf-8")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(RAW_PATH, dtype={"unit_price": object})
    clean_df, quarantined_df, audit = clean_dataset(raw_df)

    # Save cleaned master CSV & quarantined CSV
    out_clean = clean_df.copy()
    for dcol in ["order_date", "customer_registration_date", "shipping_date", "return_date"]:
        out_clean[dcol] = out_clean[dcol].dt.strftime("%Y-%m-%d")

    out_clean.to_csv(PROCESSED_DIR / "cleaned_dataset.csv", index=False)
    quarantined_df.to_csv(PROCESSED_DIR / "quarantined_invalid_rows.csv", index=False)

    table_counts = export_normalized_tables(clean_df, CATALOG_PATH, PROCESSED_DIR)
    write_quality_reports(audit, table_counts, PROCESSED_DIR, REPORT_PATH)

    print(f"Cleaning complete: {audit['raw_rows']:,} raw -> {audit['clean_rows']:,} clean rows")
    print(f"Quarantined corrupt rows: {audit['quarantined_corrupt_rows']:,}")
    print(f"Net qualifying revenue: ${audit['net_qualifying_revenue']:,.2f}")
    print(f"Normalized tables written to: {PROCESSED_DIR}")
    print(f"Data quality report written to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
