# Database Schema & Data Model Documentation (Phase 4)

## 1. Schema Architecture

The NovaCart database follows **Third Normal Form (3NF)** for transactional integrity across 5 core tables, paired with a **Star-Schema-ready Analytical Views layer** (`sql/11_business_views.sql`) for downstream SQL analysis and Power BI reporting.

![ER Diagram](er_diagram.png)

---

## 2. Table Definitions

| Table | Role | Primary Key | Foreign Keys | Grain |
|---|---|---|---|---|
| `customers` | Customer Dimension | `customer_id` | — | 1 row per unique customer (`18,500`) |
| `products` | Product Dimension | `product_id` | — | 1 row per unique SKU (`180`) |
| `orders` | Order Header Fact | `order_id` | `customer_id -> customers` | 1 row per unique order (`62,994`) |
| `order_items` | Order Line Fact | `order_item_id` | `order_id -> orders`, `product_id -> products` | 1 row per SKU per order (`127,565`) |
| `returns` | Returns Fact | `return_id` | `order_id -> orders`, `order_item_id -> order_items`, `product_id -> products` | 1 row per returned line item |

---

## 3. Referential Integrity, Constraints & Indexing

- **Check Constraints**: Enforced on `unit_price > 0`, `quantity > 0`, `discount BETWEEN 0 AND 1`, `shipping_cost >= 0`, `return_quantity > 0`, and enumerated `order_status` / `delivery_status` / `return_status` values.
- **Indexes** (`sql/04_constraints_and_indexes.sql`): Indexed all foreign keys (`customer_id`, `order_id`, `product_id`, `order_item_id`), date keys (`order_date`, `registration_date`, `return_date`), and high-selectivity slice columns (`category`, `subcategory`, `customer_segment`, `order_status`).
- **PostgreSQL & SQLite Execution Parity**:
  - `sql/01`–`04` provide standard PostgreSQL DDL/load scripts.
  - `src/build_database.py` builds the identical normalized schema inside SQLite (`data/processed/ecommerce_analytics.db`) with `PRAGMA foreign_keys = ON`, validates zero FK violations, and installs all analytical views.

---

## 4. Analytical Views Layer (`sql/11_business_views.sql`)

| View Name | Purpose |
|---|---|
| `vw_qualifying_order_items` | Pre-joined line items filtered to `order_status = 'Completed'`, linking return deductions to compute `net_line_revenue` |
| `vw_qualifying_orders` | Order-grain rollup computing basket size, gross order sales, and net qualifying order revenue |
| `vw_customer_summary` | Customer-grain rollup computing total orders, historical net CLV, customer AOV, first/last order dates, recency, and average inter-purchase interval via `LAG()` |
| `vw_product_performance` | SKU-grain rollup of qualifying orders, units sold, return rate, gross sales, and net revenue |
| `vw_monthly_kpis` | Monthly executive scorecard decomposing New vs. Returning customers, orders, units, net revenue, and AOV |
