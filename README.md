# E-Commerce Product Analytics: Customer Behaviour, Retention & Revenue Intelligence

> **Live Interactive Dashboard**: https://guneev15.github.io/ecommerce-product-analytics/

An end-to-end, production-style Business Intelligence and SQL Analytics system analyzing **127,565 cleaned transactional line items** (`60,718` qualifying orders, `18,237` active customers, `\$18.97M` net revenue) across 24 months (`2024-01-01` to `2025-12-31`).

---

## 1. Project Overview

**NovaCart Retail** (a simulated multi-category e-commerce retailer) processes thousands of orders monthly across six merchandise categories (`Electronics`, `Home & Kitchen`, `Apparel & Footwear`, `Beauty & Personal Care`, `Sports & Outdoors`, and `Books & Media`), yet lacked unified visibility into customer retention, lifetime value concentration, repeat purchase drivers, and return leakage.

This project transforms raw, anomaly-ridden transactional logs into a normalized relational SQL database, 36 executed SQL analytical queries across 9 modules, a canonical KPI framework, an executed Python EDA notebook, a 5-page Power BI dashboard specification & visual suite, automated cross-platform reconciliation tests, and prioritized strategic recommendations.

---

## 2. Business Problem & Objectives

### Business Problem
Leadership relied on aggregate monthly sales reports without understanding:
- Which customer segments and CLV deciles drive sustainable revenue
- Whether high-revenue categories retain customers or create "one-and-done" churn
- How fast cohorts decay after Month 0 and which high-value buyers are currently lapsing
- How cancellations and product returns erode gross sales

### Project Objectives
1. Engineer a deterministic Python data-cleaning pipeline with auditable before/after quality metrics.
2. Design a normalized 3NF relational database with enforced PK/FK constraints, indexes, and analytical views.
3. Answer 12 core management questions using SQL-first analytics (CTEs, window functions, cohort matrices, RFM quintiles).
4. Guarantee 100% KPI reconciliation across Python, SQL, and Power BI DAX definitions.
5. Deliver executive-ready dashboards and prioritized, evidence-backed retention/revenue recommendations.

---

## 3. Technologies Used

| Layer | Tools & Purpose |
|---|---|
| **SQL Analytics & Database** | PostgreSQL DDL (`sql/01`–`04`) + SQLite 3.45.3 local execution engine (`ecommerce_analytics.db`), Views, CTEs, Window Functions (`RANK`, `DENSE_RANK`, `LAG`, `LEAD`, `NTILE`, `ROW_NUMBER`) |
| **Python Processing & EDA** | Python 3.12, Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook (`nbformat` / `nbconvert`) |
| **Business Intelligence** | Power BI Star Schema CSVs (`dim_date`, `dim_customers`, `dim_products`, `fact_*`), DAX Measures Library, JSON Theme, 5-Page 16:9 Visual Renders |
| **Quality & Testing** | Automated `unittest` suite validating schema, PK/FK integrity, business logic, and Python-vs-SQL KPI parity |

---

## 4. Dataset Source & Provenance

- **Provenance**: **100% Synthetic Dataset** generated reproducibly (`seed=42`) via [`src/data_generation.py`](src/data_generation.py).
- **Why Synthetic**: Public datasets (such as UCI Online Retail) omit critical attributes required here—Category/Subcategory hierarchy, Brand, Payment Method, Discount %, Customer Segment, Registration Date, Shipping Date/Cost, and structured Return Reasons. Rather than fabricating unsupported columns onto partial public data, a seeded statistical simulation models realistic seasonality, Pareto CLV concentration, category-specific retention & return profiles, and intentional raw-data defects (`128,125` raw rows).
- **Full Schema**: See [`data/data_dictionary.md`](data/data_dictionary.md).

---

## 5. Technical Architecture

```
Raw CSV (128,125 rows w/ realistic anomalies)
   │
   ▼  src/data_cleaning.py
Cleaned Normalized CSVs (customers, products, orders, order_items, returns)
   │
   ▼  src/build_database.py + sql/01..04, 11
Relational SQL Database (3NF Tables, PK/FK Constraints, Indexes, 5 Analytical Views)
   │
   ▼  src/run_sql_analysis.py + sql/05..10
36 Executed SQL Analysis Outputs (Modules A–I)
   │
   ├──► notebooks/exploratory_data_analysis.ipynb (Python EDA + Charts)
   ├──► src/feature_engineering.py ──► Power BI Star Schema + DAX + 5 Dashboard Pages
   └──► tests/test_data_quality.py & test_kpis.py ──► reports/business_insights.md
```

Detailed planning, stakeholder requirements, and roadmap are documented in [`docs/architecture.md`](docs/architecture.md).

---

## 6. Database Schema & ER Diagram

Five normalized 3NF tables (`customers`, `products`, `orders`, `order_items`, `returns`) plus 5 reusable analytical views (`vw_qualifying_order_items`, `vw_qualifying_orders`, `vw_customer_summary`, `vw_product_performance`, `vw_monthly_kpis`):

![ER Diagram](docs/er_diagram.png)

Full schema details: [`docs/database_schema.md`](docs/database_schema.md).

---

## 7. Data Cleaning Methodology

[`src/data_cleaning.py`](src/data_cleaning.py) transforms `128,125` raw records into `127,565` validated line items (`data/processed/cleaning_summary.csv`):
- Removed `450` exact duplicates while preserving legitimate multi-item baskets (`2.02` avg items/order).
- Parsed `65` string-formatted `"$"` unit prices and standardized `3,191` category labels and `1,896` payment methods.
- Quarantined `110` corrupt non-positive quantity/price rows while retaining `1,261` legitimate high-value B2B/Corporate outliers (`> $1,095.34`).
- Imputed `957` missing `customer_location` values, `638` missing `payment_method` values, `120` missing `shipping_date` values on Completed orders, and repaired `45` invalid `shipping_date < order_date` rows.
- Recalculated `665` mismatched `total_sales` rows (`ROUND(quantity * unit_price * (1 - discount), 2)`).

Full audit report: [`reports/data_quality_report.md`](reports/data_quality_report.md).

---

## 8. SQL Analytical Modules (Modules A–I)

| File | Modules Covered | Key Techniques |
|---|---|---|
| [`sql/05_exploratory_analysis.sql`](sql/05_exploratory_analysis.sql) | **A** (Overall Performance) & **I** (Returns/Cancellations) | CTEs, `LAG()` MoM/YoY growth, conditional aggregation |
| [`sql/06_customer_analysis.sql`](sql/06_customer_analysis.sql) | **B** (Customer Behaviour) & **C** (Historical CLV) | `RANK()`, `DENSE_RANK()`, `LAG()` inter-purchase intervals, `NTILE(10)` deciles, exact SQL median |
| [`sql/07_revenue_analysis.sql`](sql/07_revenue_analysis.sql) | **F** (Product/Category) & **H** (Sales Trends) | Weekly/DOW/Seasonal index, top/bottom SKU ranking |
| [`sql/08_repeat_purchase_analysis.sql`](sql/08_repeat_purchase_analysis.sql) | **D** (Repeat Purchase Analysis) | First-purchase category attribution (`ROW_NUMBER()`), New vs Returning monthly split |
| [`sql/09_cohort_retention.sql`](sql/09_cohort_retention.sql) | **E** (Cohort Retention Analysis) | Calendar-month cohort matrix (`M0`–`M23`), uncensored weighted retention curve (`max_observable_months`) |
| [`sql/10_rfm_segmentation.sql`](sql/10_rfm_segmentation.sql) | **G** (RFM Segmentation) | `NTILE(5)` quintile scoring across Recency, Frequency, Monetary + 7 actionable segments |
| [`sql/11_business_views.sql`](sql/11_business_views.sql) | Reusable Business Views | Canonical qualifying-order filtering (`order_status = 'Completed'`) |

---

## 9. Canonical KPI Framework

All metrics share identical definitions across SQL, Python, and Power BI DAX ([`docs/kpi_framework.md`](docs/kpi_framework.md)):

| KPI | Measured Value (2024–2025) | Definition |
|---|---:|---|
| **Total Net Revenue** | **\$18,974,742.08** | Net qualifying line sales (`Completed` orders minus return deductions) |
| **Gross Completed Sales** | **\$19,775,104.66** | Completed line sales prior to return deductions (`\$800,362.58`) |
| **Total Qualifying Orders** | **60,718** | Distinct `Completed` orders (`3.61%` cancelled orders excluded) |
| **Total Active Customers** | **18,237** | Unique customers with $\ge 1$ qualifying order |
| **Average Order Value (AOV)** | **\$312.51** | Total Net Revenue / Total Qualifying Orders |
| **Average CLV (Historical)** | **\$1,040.45** | Mean 24-month net revenue per active customer (Median: `\$614.99`) |
| **Repeat Purchase Rate** | **60.79%** | `11,087` customers with $\ge 2$ qualifying orders / `18,237` active customers |
| **Unit Return Rate** | **3.71%** | `7,919` returned units / `213,332` delivered units |

---

## 10. Customer Segmentation Methodology (RFM)

Snapshot date `2025-12-31` using `NTILE(5)` quintiles for Recency (`R=5` most recent), Frequency (`F=5` highest orders), and Monetary (`M=5` highest net CLV):

| RFM Segment | Customers | % Base | Net Revenue | % Revenue | Avg CLV | Avg Recency |
|---|---:|---:|---:|---:|---:|---:|
| **At Risk** (`R<=2, F>=3, M>=3`) | 3,891 | 21.34% | \$6,369,554.66 | **33.57%** | \$1,637.00 | 315.9d |
| **Loyal Customers** (`R>=3, F>=3`) | 4,659 | 25.55% | \$5,066,116.70 | **26.70%** | \$1,087.38 | 102.8d |
| **Champions** (`R>=4, F>=4, M>=4`) | 1,777 | 9.74% | \$4,518,598.81 | **23.81%** | \$2,542.82 | 45.4d |
| **New & Promising** (`R>=4, F<=2`) | 3,221 | 17.66% | \$1,250,768.88 | 6.59% | \$388.32 | 43.8d |
| **Hibernating** (`R<=2, F>=2`) | 2,030 | 11.13% | \$1,132,002.07 | 5.97% | \$557.64 | 362.3d |
| **Need Attention** (`R=3, F<=2`) | 1,284 | 7.04% | \$487,357.85 | 2.57% | \$379.56 | 153.9d |
| **Lost Customers** (`R<=2, F=1`) | 1,375 | 7.54% | \$150,343.11 | 0.79% | \$109.34 | 373.8d |

---

## 11. Power BI Dashboard Suite

- **Power BI Project (`.pbip`)**: [`powerbi/ecommerce_dashboard.pbip`](powerbi/ecommerce_dashboard.pbip) (with TMDL [`ecommerce_dashboard.SemanticModel/`](powerbi/ecommerce_dashboard.SemanticModel) + [`ecommerce_dashboard.Report/`](powerbi/ecommerce_dashboard.Report), `8` tables, `5` relationships, `34` DAX measures, `5` 16:9 pages, `62` visuals, and [`novacart_theme.json`](powerbi/novacart_theme.json)).
- **Engine Verification**: Validated via Power BI Desktop v2.160.1151.0 (`Microsoft.PowerBI.Tabular.dll` TMDL deserialization + live `msmdsrv.exe` refresh + `AdomdClient` DAX query reconciliation matching Python & SQL with `0.0000` diff). To export a standalone `.pbix` binary from the `.pbip`, open `powerbi/ecommerce_dashboard.pbip` in Power BI Desktop and choose **File -> Save As -> Power BI file (`.pbix`)** (see [`powerbi/powerbi_setup_guide.md`](powerbi/powerbi_setup_guide.md)).

### Page 1 — Executive Overview
![Page 1 Executive Overview](powerbi/dashboard_screenshots/page_1_executive_overview.png)

### Page 2 — Customer Intelligence
![Page 2 Customer Intelligence](powerbi/dashboard_screenshots/page_2_customer_intelligence.png)

### Page 3 — Retention & Cohort Analysis
![Page 3 Retention Cohorts](powerbi/dashboard_screenshots/page_3_retention_cohorts.png)

### Page 4 — Product & Category Performance
![Page 4 Product Category](powerbi/dashboard_screenshots/page_4_product_category.png)

### Page 5 — Customer Segmentation & RFM
![Page 5 RFM Segmentation](powerbi/dashboard_screenshots/page_5_rfm_segmentation.png)

---

## 12. Key Business Insights & Strategic Recommendations

1. **\$6.37M (33.57% of revenue) sits in the `At Risk` segment** (`3,891` historically high-value customers averaging `5.10` orders and `315.9` days inactive) -> Launch a **90/150/210-day automated win-back sequence** (`P0`).
2. **Electronics generates 39.94% of revenue (\$7.58M) but has the lowest acquisition retention (`44.38%`)**, whereas Beauty & Personal Care achieves `83.54%` -> Build a **Day-14/35 post-purchase cross-category bridge** into consumables & home organization (`P0`).
3. **Repeat buyers (`60.79%`) generate `85.11%` of revenue** (`\$16.15M`), and Top 10% CLV customers deliver `38.42%` -> Shift `Champions` to non-discount VIP perks and concentrate promos on `New & Promising` 45-day second-order conversion (`P1`).
4. **Corporate accounts (`13.94%` of base) drive `34.05%` of revenue** at `\$2,541.68` avg CLV (3.2x Consumer) -> Launch B2B concierge pricing & 103-day reorder reminders (`P1`).
5. **Apparel & Footwear drives `40.2%` of all unit returns (`9.51%` return rate, `\$219.77K` lost)** largely from `Size/Fit Issue` (`29.08%` of returns) -> Deploy fit-finder tooling & Electronics QC packaging audits (`P1`).

Full evidence & scenario impact analysis: [`reports/business_insights.md`](reports/business_insights.md).

---

## 13. Project Directory Structure

```
ecommerce-product-analytics/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                        # Raw generated dataset & generation metadata
│   ├── processed/                  # Clean CSVs, SQLite DB, sql_outputs/, powerbi_star_schema/
│   └── data_dictionary.md
├── notebooks/
│   └── exploratory_data_analysis.ipynb
├── src/
│   ├── data_generation.py
│   ├── data_cleaning.py
│   ├── build_database.py
│   ├── run_sql_analysis.py
│   ├── feature_engineering.py
│   ├── generate_dashboard_visuals.py
│   ├── create_eda_notebook.py
│   └── data_validation.py
├── sql/
│   ├── 01_create_database.sql
│   ├── 02_create_tables.sql
│   ├── 03_load_data.sql
│   ├── 04_constraints_and_indexes.sql
│   ├── 05_exploratory_analysis.sql
│   ├── 06_customer_analysis.sql
│   ├── 07_revenue_analysis.sql
│   ├── 08_repeat_purchase_analysis.sql
│   ├── 09_cohort_retention.sql
│   ├── 10_rfm_segmentation.sql
│   └── 11_business_views.sql
├── powerbi/
│   ├── ecommerce_dashboard.pbip
│   ├── ecommerce_dashboard.SemanticModel/
│   ├── ecommerce_dashboard.Report/
│   ├── dax_measures.md
│   ├── novacart_theme.json
│   ├── powerbi_setup_guide.md
│   └── dashboard_screenshots/
├── reports/
│   ├── data_quality_report.md
│   ├── exploratory_analysis.md
│   ├── business_insights.md
│   └── final_project_report.md
├── tests/
│   ├── test_data_quality.py
│   └── test_kpis.py
└── docs/
    ├── architecture.md
    ├── database_schema.md
    ├── er_diagram.png
    ├── kpi_framework.md
    └── project_walkthrough.md
```

---

## 14. Installation & Reproducible Execution

```bash
# 1. Clone & install Python dependencies
pip install -r requirements.txt

# 2. Generate raw dataset (128,125 rows) -> Clean & normalize -> Build SQLite DB + ER diagram
python src/data_generation.py
python src/data_cleaning.py
python src/build_database.py

# 3. Execute all 36 SQL business analysis queries (Modules A–I)
python src/run_sql_analysis.py

# 4. Export Power BI star schema, build .pbip project, render 5 dashboard visuals & execute EDA notebook
python src/feature_engineering.py
python src/build_powerbi_project.py
python src/generate_dashboard_visuals.py
jupyter nbconvert --to notebook --execute --inplace notebooks/exploratory_data_analysis.ipynb

# 5. Run cross-platform validation (Python, SQL & Power BI) & unit tests (14/14 passing)
python src/data_validation.py
python src/validate_powerbi.py
python -m unittest discover -s tests -v
```

For opening the Power BI Project and saving as `.pbix`, follow [`powerbi/powerbi_setup_guide.md`](powerbi/powerbi_setup_guide.md).

---

## 15. Limitations & Future Improvements

- **Limitations**:
  - Data is synthetically modeled (`seed=42`) and excludes marketing channel attribution, ad spend (CAC), and product COGS/gross margin %.
  - Historical CLV reflects cumulative 24-month observed net revenue rather than a probabilistic future-value forecast.
  - Native `.pbix` binary requires Power BI Desktop on a Windows GUI workstation.
- **Future Improvements**:
  - Add probabilistic predictive CLV (`BG/NBD` + `Gamma-Gamma` via `lifetimes`/`PyMC-Marketing`).
  - Integrate marketing channel/UTM touchpoints for CAC payback and ROAS modeling.
  - Deploy automated anomaly alerting and incremental daily ETL via Airflow or dbt + PostgreSQL.
