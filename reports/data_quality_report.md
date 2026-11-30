# Data Quality & Cleaning Report (Phase 3)

## 1. Executive Summary

- **Source File**: `data/raw/ecommerce_raw.csv`
- **Raw Records**: `128,125`
- **Clean Records**: `127,565` (`560` rows removed: `450` exact duplicates + `110` corrupt quantity/price records)
- **Normalized Output Tables**:
  - `customers.csv`: `18,500` rows
  - `products.csv`: `180` rows
  - `orders.csv`: `62,994` rows
  - `order_items.csv`: `127,565` rows
  - `returns.csv`: `5,887` rows

---

## 2. Before & After Cleaning Metrics

| Check / Transformation | Count | Resolution Applied |
|---|---:|---|
| Exact duplicate rows removed | 450 | Dropped exact duplicates while preserving legitimate multi-item orders |
| String currency values parsed | 65 | Stripped `$` and `,` symbols and cast `unit_price` to numeric |
| Category text standardized | 3,191 | Trimmed whitespace and mapped to canonical category names |
| Payment method standardized | 1,896 | Trimmed whitespace and mapped to canonical tender names |
| Corrupt rows quarantined | 110 | Isolated `quantity <= 0` or `unit_price <= 0` into `quarantined_invalid_rows.csv` |
| `total_sales` mismatches fixed | 665 | Recomputed `ROUND(quantity * unit_price * (1 - discount), 2)` |
| Missing `shipping_date` (Completed) | 120 | Imputed with `order_date + 2 days` |
| Invalid `shipping_date < order_date` | 45 | Corrected to `order_date + 2 days` |
| Retained high-value P99+ items | 1,261 | Legitimate B2B/Corporate & high-ticket items (`> $1,095.34`) retained |

---

## 3. Missing Value Assessment (Before vs. After)

| Column | Missing Before | % Before | Missing After | % After | Disposition |
|---|---:|---:|---:|---:|---|
| `customer_location` | 960 | 0.749% | 0 | 0.000% | Backfilled by customer_id / 'Unknown' |
| `payment_method` | 640 | 0.499% | 0 | 0.000% | Backfilled by order_id / customer mode |
| `shipping_date` | 4,817 | 3.760% | 4,675 | 3.665% | Imputed for Completed; retained NULL for Cancelled |
| `return_date` | 122,214 | 95.386% | 121,678 | 95.385% | Retained NULL for non-returned items |
| `return_reason` | 122,214 | 95.386% | 121,678 | 95.385% | Retained NULL for non-returned items |

---

## 4. Business Logic & Revenue Reconciliation

- **Gross Completed Line Sales**: `$19,775,104.66`
- **Return Deductions (Completed Orders)**: `$800,362.58`
- **Net Qualifying Revenue**: `$18,974,742.08`
- **Cancelled Order Handling**: Cancelled orders (`order_status = 'Cancelled'`) contribute `$0.00` to `net_sales`, have `NULL` `shipping_date`, and are excluded from qualifying order, CLV, and retention counts.
