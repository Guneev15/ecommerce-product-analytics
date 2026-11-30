# Power BI Dashboard Implementation Guide (Phase 7)

> **Power BI Project Status**: Now that **Microsoft Power BI Desktop (v2.160.1151.0)** is installed on this machine, the complete Power BI Project has been built and verified directly against Power BI Desktop's engine:
> - **Project File**: [`powerbi/ecommerce_dashboard.pbip`](ecommerce_dashboard.pbip)
> - **TMDL Semantic Model**: [`powerbi/ecommerce_dashboard.SemanticModel/`](ecommerce_dashboard.SemanticModel) (`8` tables, `5` Star Schema `1:*` relationships, `34` canonical DAX measures, validated by `Microsoft.PowerBI.Tabular.TmdlSerializer`)
> - **Report Definition**: [`powerbi/ecommerce_dashboard.Report/`](ecommerce_dashboard.Report) (`5` 16:9 `1280x720` pages, `62` visuals, custom theme [`novacart_theme.json`](novacart_theme.json) registered in `StaticResources`)
> - **Live DAX Engine Verification**: Refreshed all 7 Star Schema CSV partitions inside Power BI Desktop's local Analysis Services engine (`msmdsrv.exe`) and verified live DAX queries via `Microsoft.PowerBI.AdomdClient.dll` (`Total Revenue = $18,974,742.08`, `Orders = 60,718`, `Customers = 18,237`, `Repeat Rate = 60.79%`, `YoY = +9.91%`).
> - **Exporting `.pbix` Binary**: Because the background automation session runs isolated from the interactive Windows desktop (`WINCOUNT=0`), GUI `File -> Save As` cannot be clicked headlessly. Open [`powerbi/ecommerce_dashboard.pbip`](ecommerce_dashboard.pbip) in Power BI Desktop, click **Refresh** if prompted, and use **File -> Save As -> Power BI file (`.pbix`)** to save `powerbi/ecommerce_dashboard.pbix`.

---

## 1. Semantic Model & Star Schema Relationships

Built programmatically via [`src/build_powerbi_project.py`](../src/build_powerbi_project.py) from `data/processed/powerbi_star_schema/`:
- **Tables**: `dim_date` (marked as Date Table on `[date]`), `dim_customers`, `dim_products`, `fact_orders`, `fact_order_items`, `fact_returns`, `fact_cohort_retention`, `_Measures` (`34` DAX measures)
- **Relationships** (Single-direction, One-to-Many `1 -> *`):
  - `dim_date[date]` -> `fact_orders[order_date]`
  - `dim_customers[customer_id]` -> `fact_orders[customer_id]`
  - `fact_orders[order_id]` -> `fact_order_items[order_id]`
  - `dim_products[product_id]` -> `fact_order_items[product_id]`
  - `fact_order_items[order_item_id]` -> `fact_returns[order_item_id]`

---

## 2. Five-Page 16:9 Dashboard Layout Specification

### Page 1 — Executive Overview (`page_1_executive_overview.png`)
- **Slicers**: Year (`dim_date[year]`), Category (`dim_products[category]`), Customer Segment (`dim_customers[customer_segment]`)
- **KPI Cards**: Total Net Revenue (`$18.97M`), Qualifying Orders (`60,718`), Active Customers (`18,237`), Average Order Value (`$312.51`), Repeat Purchase Rate (`60.79%`), Avg Historical CLV (`$1,040.45`)
- **Visuals**: Monthly Net Revenue Trend (Line), Monthly Qualifying Orders (Column), Revenue Share by Category (Donut), Net Revenue by Category (Bar), New vs. Returning Revenue (Stacked Column), Top 10 Products by Net Revenue (Horizontal Bar).

### Page 2 — Customer Intelligence (`page_2_customer_intelligence.png`)
- **Slicers**: Account Segment, RFM Segment
- **KPI Cards**: Active Customers, Avg Historical CLV, Repeat Purchase Rate, Avg Orders/Customer (`3.33`), Repeat Revenue Share (`85.11%`)
- **Visuals**: Net Revenue by Account Segment, Average CLV by Account Segment, Repeat vs. One-Time Customer Revenue (Donut), Top 10 Customers by Historical CLV, Active Customers & Orders by Location.

### Page 3 — Retention & Cohort Analysis (`page_3_retention_cohorts.png`)
- **Visuals**: Monthly Cohort Retention Matrix Heatmap (`pivotTable` over `fact_cohort_retention`), Returning Revenue Share % by Month (Line), Avg Days Between Orders by Segment (`116.1d` overall).

### Page 4 — Product & Category Performance (`page_4_product_category.png`)
- **Slicers**: Category, Year
- **Visuals**: Category Revenue/AOV/Return Scorecard Table, Top 10 Subcategories by Net Revenue, Top 10 Products by Net Revenue, Top 10 Products by Net Units, Unit Return Rate % by Category.

### Page 5 — Customer Segmentation & RFM (`page_5_rfm_segmentation.png`)
- **Slicers**: RFM Segment, Account Tier
- **Visuals**: Net Revenue by RFM Segment, Customer Count by RFM Segment, RFM Segment Scorecard Table, Top 25 High-Value Win-Back Targets Table.
