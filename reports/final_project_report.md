# Final Project Report — E-Commerce Product Analytics (Phases 1–12)

## 1. Executive Summary

This project delivers an end-to-end **E-Commerce Product Analytics & Customer Behaviour Intelligence System** for **NovaCart Retail** (a simulated 24-month multi-category e-commerce business). Across **60,718 qualifying orders** and **18,237 active customers**, the business generated **\$18,974,742.08** in net revenue (`\$19,775,104.66` gross completed sales less `\$800,362.58` in return deductions), expanding **+9.91% YoY** from 2024 (`\$9.04M`) to 2025 (`\$9.94M`).

While topline growth is healthy, SQL cohort and RFM diagnostics uncover three structural priorities:
1. **\$6.37M (33.57% of net revenue)** resides in the **At Risk** RFM segment (`3,891` historically loyal buyers averaging `315.9` days since last purchase).
2. **Electronics** drives `39.94%` of revenue (`\$7.58M`) yet exhibits the weakest first-purchase repeat rate (`44.38%`), compared to `83.54%` for **Beauty & Personal Care**.
3. **Apparel & Footwear** generates `40.2%` of all returned units (`9.51%` unit return rate; `\$219.77K` lost), primarily from `Size/Fit Issue` (`29.08%` of all returns).

---

## 2. Phase-by-Phase Execution & Verification Audit

| Phase | Deliverable | Verified Result |
|---|---|---|
| **Phase 1** | Planning & Architecture | `docs/architecture.md`, `requirements.txt`, `.gitignore`, `LICENSE` |
| **Phase 2** | Dataset Generation & Dictionary | `128,125` raw rows (`seed=42`), `63,008` orders, `18,500` customers, `180` SKUs |
| **Phase 3** | Data Cleaning & Quality Audit | `127,565` clean rows (`450` duplicates dropped, `110` corrupt rows quarantined, `665` totals recalculated) |
| **Phase 4** | Relational DB & ER Diagram | 5 3NF tables in `ecommerce_analytics.db`, 0 FK violations, `docs/er_diagram.png` |
| **Phase 5** | SQL Business Analysis | 36 named queries (`sql/05`–`10`) + 5 views (`sql/11`) executed cleanly |
| **Phase 6** | KPI Framework & Python EDA | `docs/kpi_framework.md`, executed `exploratory_data_analysis.ipynb`, `reports/exploratory_analysis.md` |
| **Phase 7** | Power BI Project & Visuals | `powerbi/ecommerce_dashboard.pbip` (TMDL `8` tables, `5` rels, `34` DAX measures, `5` pages / `62` visuals), live DAX-verified in Power BI Desktop v2.160.1151.0, plus 5 16:9 visual renders |
| **Phase 8** | Business Insights & Strategy | 7 structured findings & P0–P2 roadmap in `reports/business_insights.md` |
| **Phase 9** | Validation & Testing | 11/11 Python-vs-SQL checks (`0.0000` diff), Power BI TMDL + live DAX validation, and 14/14 `unittest` suite passing |
| **Phases 10–12** | GitHub Repo & Interview Prep | `README.md`, `reports/final_project_report.md`, `docs/project_walkthrough.md` |

---

## 3. Core Financial & Customer Scorecard

- **Total Net Revenue**: `\$18,974,742.08` (`+9.91% YoY`)
- **Qualifying Orders / Active Customers**: `60,718` orders / `18,237` customers (`3.33` orders/customer)
- **Average Order Value (AOV)**: `\$312.51` (`2024`: `\$306.49` $\to$ `2025`: `\$318.18`, `+3.81% YoY`)
- **Historical CLV**: Mean `\$1,040.45` | Median `\$614.99` | Top 10% Decile share: `38.42%` (`\$7.29M`)
- **Repeat Purchase Rate**: `60.79%` (`11,087` repeat buyers generating `85.11%` of net revenue)
- **Cohort Retention (Uncensored Weighted Curve)**: `M0 = 100.0%` $\to$ `M1 = 14.14%` $\to$ `M2 = 20.54%` $\to$ `M6 = 21.77%` $\to$ `M12 = 19.20%`
- **Cancellations & Returns**: `3.61%` order cancellation rate (`2,276` orders); `3.71%` unit return rate (`7,919` units, `\$800,362.58` deducted)

---

## 4. Acceptance Criteria Verification

All applicable project acceptance criteria are verified:
- Dataset exceeds 100,000 transactions (`127,565` clean line items) with full provenance transparency.
- Relational schema, constraints, indexes, and all 36 SQL queries execute cleanly with zero errors.
- Cross-platform KPI parity (`0.0000` discrepancy) across Python, SQL, and live Power BI DAX is confirmed via automated tests (`tests/test_data_quality.py`, `tests/test_kpis.py`, `tests/test_powerbi.py`).
- Power BI Project (`powerbi/ecommerce_dashboard.pbip` with TMDL Semantic Model + 5-page Report), DAX measures, and 5 executive dashboard visuals are complete and verified against Power BI Desktop v2.160.1151.0 (use `File -> Save As -> .pbix` inside Power BI Desktop if a single-file `.pbix` binary copy is needed).
