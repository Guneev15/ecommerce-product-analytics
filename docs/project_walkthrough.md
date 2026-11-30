# Project Presentation & Data Analyst Interview Prep (Phase 12)

---

## Part A — 12-Slide Executive Project Presentation Outline

### Slide 1: Business Problem
- NovaCart Retail generated nearly \$19M over two years across 60K+ completed orders, yet leadership only tracked aggregate monthly sales.
- Core blind spots: customer retention drop-off, high-CLV churn risk, category retention divergence, and return leakage.

### Slide 2: Project Objectives
- Build an auditable, SQL-first Customer & Revenue Intelligence System reconciling Python, SQL, and Power BI to the penny.
- Identify actionable levers to grow Repeat Purchase Rate (`60.79%`), protect high-CLV tiers, and curb return losses (`\$800.4K`).

### Slide 3: Dataset Overview & Provenance
- **128,125** raw transactional line items (`127,565` clean) spanning **2024–2025** across **18,500** customers and **180** SKUs in 6 categories.
- **100% synthetic, seeded (`seed=42`)** model engineered to capture seasonality, B2B/Consumer behavior, and intentional upstream anomalies without fabricating columns onto incomplete public datasets.

### Slide 4: Data Cleaning & Quality Engineering
- Quarantined `110` corrupt negative/zero rows while intentionally **retaining `1,261` legitimate high-value B2B/Corporate outliers** (`> \$1,095.34`).
- Deduplicated `450` exact duplicate rows without collapsing legitimate multi-item orders (`2.02` items/order).
- Repaired `665` `total_sales` mismatches, `165` shipping-date anomalies, `957` missing locations, and `638` missing payment methods.

### Slide 5: Relational Database Architecture
- Normalized **3NF** schema (`customers`, `products`, `orders`, `order_items`, `returns`) with strict PK/FK constraints, 16 analytical indexes, and 5 reusable views (`vw_*`).
- Dual-dialect support: PostgreSQL DDL (`sql/01`–`04`) + executable SQLite 3.45 analytics engine.

### Slide 6: SQL Analytical Engine (Modules A–I)
- 36 production queries executed cleanly across Overall Growth, Customer Behavior, Historical CLV, Repeat Purchase, Cohort Retention, Product/Category, RFM Segmentation, Seasonality, and Returns.
- Heavy use of CTEs, `LAG()`/`LEAD()`, `RANK()`/`DENSE_RANK()`, `NTILE()`, and conditional aggregation.

### Slide 7: Canonical KPI Framework
- Single-source definitions enforced via `vw_qualifying_order_items` (`order_status = 'Completed'`, net of returns) and validated across Python, SQL, and DAX with `0.0000` discrepancy.

### Slide 8: Customer Value & Segmentation Insights
- Top 10% CLV decile generates **38.42%** of net revenue (`\$7.29M`); `Corporate` accounts (`13.94%` of base) deliver **34.05%** of revenue at `\$2,541.68` avg CLV (3.2x Consumer).
- **RFM Alert**: `At Risk` holds **\$6.37M (33.57% of revenue)** across `3,891` multi-order buyers averaging `315.9` days inactive.

### Slide 9: Power BI Dashboard Suite
- 5-page 16:9 Star Schema design (`dim_date`, `dim_customers`, `dim_products`, `fact_orders`, `fact_order_items`, `fact_returns`, `fact_cohort_retention`) with 25+ DAX measures and cohesive Navy/Blue/Teal theme.

### Slide 10: Key Analytical Findings
- **Growth**: `+9.91%` YoY (`+5.87%` orders, `+3.81%` AOV), peaking Nov/Dec (`1.21x`/`1.37x`) and Fri–Sun (`43.9%` of weekly revenue).
- **Category Paradox**: Electronics leads revenue (`39.94%`) with lowest acquisition repeat rate (`44.38%`), while Beauty achieves `83.54%`.
- **Return Leakage**: Apparel & Footwear drives `40.2%` of returned units (`9.51%` return rate) due to `Size/Fit Issue`.

### Slide 11: Prioritized Strategic Recommendations
- **P0**: 90/150/210-day `At Risk` win-back campaign; Day-14/35 Electronics-to-Consumables cross-sell bridge.
- **P1**: Apparel fit-finder + Electronics QC packaging audit; Corporate concierge tier; non-discount `Champions` VIP perks.
- **P2**: Q1 holiday-buyer reactivation (`Jan–Feb` trough) and Mon/Tue AOV bundle thresholds.

### Slide 12: Conclusion & Engineering Rigor
- End-to-end reproducibility (`11/11` automated validation tests passing), transparent limitations, and clear next steps (predictive BG/NBD CLV, marketing attribution).

---

## Part B — 18 Likely Interview Questions & Model Answers

### SQL & Database Design

**Q1. Why did you separate `orders` and `order_items` instead of storing a single flat transactions table in SQL?**
> A single flat table duplicates order-header attributes (`customer_id`, `order_date`, `shipping_cost`, `payment_method`) across every line item in multi-item baskets (`2.02` items/order here). Summing `shipping_cost` or counting rows directly on a flat table causes double-counting bugs. Normalizing into `orders` (order grain) and `order_items` (SKU-order grain) enforces 3NF integrity and ensures `AVG(order_net_revenue)` and `COUNT(DISTINCT order_id)` are structurally unambiguous.

**Q2. Explain how you computed average days between purchases in SQL.**
> Using a CTE over `vw_qualifying_orders` (restricted to `Completed` orders), I partitioned by `customer_id` ordered by `(order_date, order_id)` and used `LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)` to pair each repeat order with the customer's prior order date. Filtering `WHERE prev_order_date IS NOT NULL` and taking `julianday(order_date) - julianday(prev_order_date)` yielded `116.1` days overall (`102.6` days for Corporate vs `119.5` days for Consumer).

**Q3. How did you calculate Median CLV in SQLite (which lacks a built-in `PERCENTILE_CONT` function)?**
> I ordered customers deterministically using `ROW_NUMBER() OVER (ORDER BY historical_clv ASC, customer_id ASC) AS rn` alongside `COUNT(*) OVER () AS n_total`, then averaged `historical_clv` where `rn IN ((n_total + 1) / 2, (n_total + 2) / 2)`. That handles both odd and even customer counts cleanly in ANSI SQL and revealed Median CLV (`\$614.99`) is ~41% lower than Mean CLV (`\$1,040.45`), proving strong right-skew.

**Q4. What is the difference between `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()` in your customer analysis?**
> `ROW_NUMBER()` assigns unique sequential integers (`1, 2, 3...`), which I used to deterministically pick each customer's first-purchased category (`ORDER BY order_date, order_id, gross_line_sales DESC`) and compute median row positions. `RANK()` leaves gaps after ties (`1, 1, 3`), while `DENSE_RANK()` assigns consecutive ranks without gaps (`1, 1, 2`), which is ideal when ranking customers by integer `total_orders` where many buyers tie at the same order count.

**Q5. How do you prevent right-censoring bias in monthly cohort retention?**
> Recent cohorts (e.g., `2025-10`) only have 2 observable months before the `2025-12-31` cutoff, so averaging `M6` across all 24 cohorts would divide by zero or artificially depress retention. In `09_cohort_retention.sql`, I computed `max_observable_months` per cohort and filtered `cs.max_observable_months >= em.month_number` when building the weighted retention curve—and restricted category acquisition retention comparisons (`e3`) to cohorts from `2024-01` to `2025-06` so every cohort had at least 6 full observable months.

---

### Data Cleaning & Validation

**Q6. Why didn't you remove statistical outliers above the 99th percentile (`> $1,095.34`)?**
> Deleting high-value lines blindly with an IQR filter would erase legitimate `Corporate` bulk orders (`quantity` up to 10, `\$819.87` AOV), distorting `Corporate` CLV (`\$2,541.68`) and top-decile concentration (`38.42%`). Instead, I separated **domain-invalid errors** (`quantity <= 0` or `unit_price <= 0`, `110` rows quarantined) from **valid high-value B2B outliers** (`1,261` rows retained).

**Q7. How did you handle missing values without introducing data leakage or distortion?**
> Missing `customer_location` (`957` rows) was backfilled deterministically from the same `customer_id`'s valid orders; missing `payment_method` (`638` rows) from the same `order_id` or customer mode; missing `shipping_date` on `Completed` orders (`120` rows) using the empirical median 2-day fulfillment lag; while `shipping_date` on `Cancelled` orders and `return_reason` on non-returned items were intentionally preserved as `NULL` because they represent valid business states.

**Q8. How did you ensure Python, SQL, and Power BI agree on every KPI?**
> I codified one canonical rule (`docs/kpi_framework.md`): only `order_status = 'Completed'` qualifies, and revenue is `net_sales = gross_line_sales - return_amount`. Automated tests (`tests/test_kpis.py` and `src/data_validation.py`) independently compute every KPI in Pandas from raw CSVs and assert parity (`Diff = 0.0000`) against SQLite views, SQL exports, and Power BI Star Schema tables.

---

### Metrics, CLV, Repeat Purchase & RFM

**Q9. Why did you use Historical CLV instead of Predictive CLV?**
> Predictive CLV models (e.g., BG/NBD + Gamma-Gamma) require explicit survival/churn assumptions and out-of-time validation; without validating forecast error, calling a projection "CLV" misleads stakeholders. Here, Historical CLV is transparently defined as realized cumulative net revenue over the 24-month observation window (`\$1,040.45` mean, `\$614.99` median), which reconciles directly to finance revenue (`\$18.97M`).

**Q10. Why did Month 2 retention (`20.54%`) rebound higher than Month 1 (`14.14%`) in the cohort curve?**
> Because our product mix has a mean inter-purchase interval of `116.1` days (and `~45–85` days for loyalists). Many repeat buyers skip Month 1 (days 1–30) and return in Month 2–4 for replenishment, so calendar-month discrete retention rises at M2 before plateauing around `19%–22%`.

**Q11. How did you handle tie-breaking in RFM `NTILE(5)` scoring?**
> When using `NTILE(5)` on discrete integers like `frequency` (`39.2%` of customers have `frequency = 1`), SQL ties can assign identical 1-order customers into different quintiles arbitrarily unless tie-breaking is deterministic. I explicitly ordered `NTILE(5)` by `(total_orders ASC, historical_clv ASC, customer_id ASC)` so higher-value 1-order customers rank consistently and results are 100% reproducible, while also verifying business rules (`New & Promising` vs `Lost Customers` split by Recency).

**Q12. How do you attribute a customer's "acquisition category" when their first order has multiple items?**
> In `08_repeat_purchase_analysis.sql` and `09_cohort_retention.sql`, I used `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date ASC, order_id ASC, gross_line_sales DESC)` to assign each customer's primary acquisition category to the highest-value line item in their very first qualifying order—avoiding double-counting customers across multiple acquisition buckets.

---

### Power BI, DAX & Dashboard Design

**Q13. Why use a Star Schema in Power BI instead of loading the 3NF tables or a single flat file?**
> Power BI's VertiPaq columnar engine optimizes single-direction `1:*` filters flowing from small dimension tables (`dim_date`, `dim_customers`, `dim_products`) down to fact tables (`fact_orders`, `fact_order_items`, `fact_returns`). Unlike a flat table, it avoids duplicating customer/product strings; unlike raw 3NF, pre-merging `order_date` and `customer_id` onto `fact_order_items` or using a clean Star Schema minimizes long relationship chains and simplifies DAX time intelligence.

**Q14. Why use `DIVIDE([Total Revenue], [Total Orders], 0)` instead of the `/` operator in DAX?**
> `DIVIDE()` safely handles divide-by-zero when a user slices to a period or category with zero orders, returning `0` (or `BLANK()`) cleanly instead of breaking visuals with `Infinity` or `NaN`.

**Q15. Why did you avoid calculated columns for KPIs like AOV or Repeat Purchase Rate?**
> Calculated columns are evaluated statically at data-refresh time and cannot respond dynamically to slicers (Date, Category, Segment). Implementing `Average Order Value` and `Repeat Purchase Rate` as DAX **measures** ensures every card and chart recalculates accurately under any filter context.

---

### Business Strategy & Stakeholder Communication

**Q16. If management only has budget for ONE retention initiative next quarter, what do you recommend and why?**
> Target the **At Risk** segment (`3,891` customers, `\$6.37M` = `33.57%` of historical revenue). Unlike cold prospects or one-time `Lost Customers`, these buyers already proved high purchase intent (averaging `5.10` orders and `\$1,637` CLV) before going silent. Reactivating even `12%–15%` via an automated 90/150/210-day win-back flow delivers the fastest ROI with minimal CAC.

**Q17. Electronics is #1 in revenue (`$7.58M`). Why flag it as a problem?**
> High topline revenue masks an acquisition-retention leak: `5,360` customers entered via Electronics, yet only `44.38%` ever placed a second order (compared to `83.54%` for Beauty & Personal Care). Without a post-purchase cross-category bridge into consumables or home accessories, Electronics acquisition relies on expensive one-time replacement cycles.

**Q18. How would you validate whether your Apparel fit-finder recommendation actually works in production?**
> Run a controlled **A/B test** on the top 10 highest-return Apparel SKUs (`i3_top_returned_products.csv`), randomizing 50% of product-page sessions to the interactive fit-finder widget. Measure two primary metrics over 60 days: **Unit Return Rate (`Size/Fit Issue`)** (guarding against conversion drop) and **Net Revenue per Session** so lower returns aren't achieved merely by deterring valid purchases.
