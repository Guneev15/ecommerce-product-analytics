# Exploratory Data Analysis Report (Phase 6)

> Executed Notebook: [`notebooks/exploratory_data_analysis.ipynb`](../notebooks/exploratory_data_analysis.ipynb)

---

## 1. Dataset Overview & Scale (Post-Cleaning)

- **Time Horizon**: 24 continuous months (`2024-01-01` through `2025-12-31`)
- **Normalized Table Counts**:
  - `customers`: `18,500` registered customer profiles (`18,237` with $\ge 1$ completed qualifying order; `263` placed only cancelled orders)
  - `products`: `180` SKUs across `6` categories and `18` subcategories
  - `orders`: `62,994` total orders (`60,718` Completed; `2,276` Cancelled, `3.61%` cancellation rate)
  - `order_items`: `127,565` line items (`2.02` average line items per qualifying order; `3.51` average units per qualifying order)
  - `returns`: `5,887` returned line items (`7,919` returned units out of `213,332` delivered units = `3.71%` unit return rate; `$800,362.58` return revenue deduction)

---

## 2. Revenue, Order Volume & YoY Growth

| Period | Qualifying Orders | Active Customers | Net Revenue | AOV |
|---|---:|---:|---:|---:|
| **2024 (Full Year)** | 29,493 | 10,092 | \$9,039,450.95 | \$306.49 |
| **2025 (Full Year)** | 31,225 | 15,544 | \$9,935,291.13 | \$318.18 |
| **YoY Change** | **+5.87%** | **+54.02%** | **+9.91%** | **+3.81%** |
| **Combined 24-Mo** | **60,718** | **18,237** | **\$18,974,742.08** | **\$312.51** |

- **Growth Decomposition**: 2025 revenue grew **+9.91% YoY**, driven primarily by order volume expansion (**+5.87%**) reinforced by a **+3.81%** increase in Average Order Value (`$306.49` $\to$ `$318.18`).
- **Seasonality**: Demand peaks sharply in **Q4** (`Nov` seasonality index `1.213`, `Dec` seasonality index `1.365`) and hits its annual trough in **Jan–Feb** (`0.751` and `0.726`). A secondary spring lift occurs in **May** (`1.132`).
- **Day-of-Week Pattern**: Weekend orders (Fri–Sun) carry `43.92%` of weekly revenue (`Sunday` `$2.81M`, `Saturday` `$2.80M`, `Friday` `$2.76M`), while `Monday` is the softest day (`$2.59M`, `13.63%`, AOV `$304.36`).

---

## 3. Customer Value & Pareto Concentration

- **Mean vs. Median CLV (Right-Skewed)**: Mean 24-month historical CLV is **\$1,040.45**, whereas Median CLV is **\$614.99** (max `\$14,426.61`).
- **Top Decile Concentration**: The top 10% of customers (`Decile 10`, avg CLV `\$3,998.46`) generate **\$7,289,192.80**, representing **38.42%** of total net revenue. By contrast, the bottom 10% (`Decile 1`, avg CLV `\$49.16`) contribute only **0.47%** (`\$89,659.73`).
- **Account Segment Disparity**: `Corporate` accounts represent just **13.94%** of active customers (`2,542`) yet generate **34.05%** of total net revenue (`\$6,460,939.03`) with an AOV of **\$819.87** and average CLV of **\$2,541.68**—over **3.2x** `Consumer` CLV (`\$793.58`).

---

## 4. Repeat Purchase, Cohort Retention & Returns

- **Repeat Purchase Rate**: **60.79%** (`11,087` repeat customers vs. `7,150` one-time buyers). Repeat customers generate **85.11%** (`\$16,150,167.24`) of total net revenue, averaging `116.1` days between orders.
- **Category Retention Divergence**:
  - **Electronics** is #1 in revenue (`$7.58M`, `39.94%`) with a `$499.28` AOV, yet suffers the **worst acquisition retention**: only **44.38%** of customers acquired on Electronics ever place a second order (and `32.15%` within-category repeat rate).
  - **Beauty & Personal Care** contributes `9.22%` of revenue (`$1.75M`) at a `$79.86` AOV, yet delivers an **83.54%** overall repeat rate after first purchase (`54.64%` within-category repeat rate).
- **Return Leakage**: **Apparel & Footwear** accounts for `40.2%` of all returned units (`3,187` of `7,919` units) with a **9.51% unit return rate** (`$219,772.54` lost), dominated by `Size/Fit Issue` (`29.08%` of all returns).
