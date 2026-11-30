# Canonical KPI Framework & Dictionary (Phase 6)

All KPIs below share **one exact business definition** across Python (`src/data_validation.py`, `tests/`), SQL (`sql/11_business_views.sql`, `sql/05..10_*.sql`), and Power BI (`powerbi/dax_measures.md`).

## Qualifying Transaction Rule
- **Qualifying Order**: `orders.order_status = 'Completed'` (`Cancelled` orders are excluded from revenue, order counts, customer activity, CLV, repeat purchase rate, and cohort retention).
- **Net Line Revenue**: `order_items.net_sales = ROUND(quantity * unit_price * (1 - discount), 2) - COALESCE(returns.return_amount, 0)` for `Completed` orders.
- **Observation Snapshot Date**: `2025-12-31`.

---

## KPI Dictionary

| KPI Name | Business Definition | Mathematical Formula | SQL Implementation | Power BI DAX | Business Relevance |
|---|---|---|---|---|---|
| **Total Revenue** | Net qualifying sales revenue after discounts and return deductions | $\sum (\text{Net Line Revenue})$ for Completed orders | `ROUND(SUM(net_line_revenue), 2)` from `vw_qualifying_order_items` | `SUM('fact_order_items'[net_sales])` (filtered to `Completed`) | Primary top-line net performance metric aligned with finance |
| **Total Orders** | Distinct qualifying orders completed in period | $|\{\text{order\_id} \mid \text{status}=\text{Completed}\}|$ | `COUNT(DISTINCT order_id)` from `vw_qualifying_orders` | `DISTINCTCOUNT('fact_orders'[order_id])` (filtered to `Completed`) | Measures transaction volume independent of basket size |
| **Total Customers** | Unique customers with $\ge 1$ qualifying order in period | $|\{\text{customer\_id} \mid \text{orders} \ge 1\}|$ | `COUNT(DISTINCT customer_id)` from `vw_qualifying_orders` | `DISTINCTCOUNT('fact_orders'[customer_id])` (filtered to `Completed`) | Tracks active customer reach |
| **Average Order Value (AOV)** | Average net revenue per qualifying order | $\frac{\text{Total Revenue}}{\text{Total Orders}}$ | `ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT order_id), 2)` | `DIVIDE([Total Revenue], [Total Orders])` | Measures basket monetization and cross-sell effectiveness |
| **Average CLV (Historical)** | Average cumulative net revenue per active customer in observation window | $\frac{\text{Total Revenue}}{\text{Total Customers}}$ | `ROUND(AVG(historical_clv), 2)` from `vw_customer_summary` | `DIVIDE([Total Revenue], [Total Customers])` | Quantifies realized customer value (strictly historical, non-predictive) |
| **Repeat Purchase Rate** | Share of active customers with $\ge 2$ distinct qualifying orders | $\frac{|\{\text{cust} \mid \text{orders} \ge 2\}|}{|\{\text{cust} \mid \text{orders} \ge 1\}|} \times 100$ | `ROUND(SUM(is_repeat_customer) * 100.0 / COUNT(*), 2)` | `DIVIDE([Repeat Customers], [Total Customers])` | Core loyalty & retention health indicator |
| **New Customers** | Customers making their very first qualifying order in the period | $|\{c \mid \text{first\_order\_month} = m\}|$ | `COUNT(DISTINCT CASE WHEN first_month = order_month ...)` | `CALCULATE(DISTINCTCOUNT(...), first_order_month = current_month)` | Measures top-of-funnel acquisition effectiveness |
| **Returning Customers** | Active customers in period who purchased in an earlier period | $|\{c \mid \text{first\_order\_month} < m\}|$ | `COUNT(DISTINCT CASE WHEN first_month < order_month ...)` | `CALCULATE(DISTINCTCOUNT(...), first_order_month < current_month)` | Tracks ongoing repeat engagement |
| **Cohort Retention Rate ($M_k$)** | % of cohort $M_0$ customers active again in calendar month $M_0 + k$ | $\frac{\text{Active in } M_0+k}{\text{Cohort Size at } M_0} \times 100$ | `e1_monthly_cohort_retention_matrix` CTE in `09_cohort_retention.sql` | Matrix ratio over Cohort Dim & Month Offset | Isolates lifecycle churn timing without survivorship bias |
| **Revenue per Customer** | Net revenue divided by unique purchasing customers in period | $\frac{\text{Total Revenue}}{\text{Unique Customers}}$ | `ROUND(SUM(order_net_revenue) * 1.0 / COUNT(DISTINCT customer_id), 2)` | `DIVIDE([Total Revenue], [Total Customers])` | Period-level customer monetization |
| **Average Purchase Frequency** | Average qualifying orders placed per active customer | $\frac{\text{Total Orders}}{\text{Unique Customers}}$ | `ROUND(SUM(total_orders) * 1.0 / COUNT(*), 2)` | `DIVIDE([Total Orders], [Total Customers])` | Measures repeat purchase depth |
| **Return Rate (Unit %)** | Returned units as a percentage of delivered units | $\frac{\sum \text{return\_quantity}}{\sum \text{quantity}} \times 100$ | `ROUND(SUM(return_quantity) * 100.0 / SUM(quantity), 2)` | `DIVIDE(SUM('fact_returns'[return_quantity]), SUM('fact_order_items'[quantity]))` | Monitors product quality, sizing fit, and margin leakage |
