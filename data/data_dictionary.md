# Data Dictionary & Dataset Provenance

## 1. Dataset Provenance

- **Business Entity**: NovaCart Retail (simulated multi-category B2C & B2B2C e-commerce retailer)
- **Data Nature**: **100% Synthetic Dataset** generated deterministically via `src/data_generation.py` (NumPy/Pandas, `seed=42`).
- **Why Synthetic Data Was Selected**: Public transactional datasets such as the UCI Online Retail dataset lack critical business attributes required by this project (Category/Subcategory hierarchy, Brand, Payment Method, Discount %, Customer Segment, Customer Registration Date, Shipping Cost/Date, Delivery Status, and structured Return Reasons). Rather than fabricating unsupported attributes onto an incomplete public dataset, a statistical simulation was engineered to produce 125,000+ realistic transactional line items spanning 24 full months (`2024-01-01` to `2025-12-31`) with realistic seasonality, Pareto/CLV concentration, category-specific retention & return profiles, and controlled raw-data quality anomalies.
- **Transparency Commitment**: No synthetic records are presented as real company data. All insights reflect the modeled behavioral dynamics and are 100% reproducible.

---

## 2. Raw Dataset Schema (`data/raw/ecommerce_raw.csv`)

| Column Name | Data Type (Clean) | Description | Business Rules / Notes |
|---|---|---|---|
| `order_item_id` | `VARCHAR(20)` | Unique identifier for each order line item (`OI-1000001`...) | Primary key of `order_items` after deduplication |
| `order_id` | `VARCHAR(20)` | Unique order identifier (`ORD-500001`...) | Multiple line items may share one `order_id` (multi-item baskets) |
| `order_date` | `DATE` | Date the order was placed (`YYYY-MM-DD`) | Spans `2024-01-01` to `2025-12-31` |
| `order_status` | `VARCHAR(20)` | Order lifecycle state (`Completed`, `Cancelled`) | Only `Completed` orders are qualifying for revenue/CLV/retention |
| `customer_id` | `VARCHAR(20)` | Unique customer identifier (`CUST-100001`...) | Foreign key to `customers` |
| `customer_name` | `VARCHAR(100)` | Synthetic full name | Generated from realistic name pools |
| `customer_location` | `VARCHAR(60)` | City and state (`City, ST`) | 12 major US metro markets; raw data includes ~0.75% missing |
| `customer_segment` | `VARCHAR(30)` | Account tier (`Consumer`, `Home Office`, `Corporate`) | Drives basket size, order quantity, and free-shipping eligibility |
| `customer_registration_date` | `DATE` | Date customer account was created | Precedes or equals customer's first `order_date` |
| `product_id` | `VARCHAR(20)` | Unique SKU identifier (`PRD-1001`...) | 180 distinct SKUs across 6 categories |
| `product_name` | `VARCHAR(120)` | Product display name | Brand + descriptor + item |
| `category` | `VARCHAR(50)` | Top-level merchandise category | 6 categories (`Electronics`, `Home & Kitchen`, `Apparel & Footwear`, `Beauty & Personal Care`, `Sports & Outdoors`, `Books & Media`) |
| `subcategory` | `VARCHAR(60)` | Secondary merchandise classification | 18 subcategories (3 per category) |
| `brand` | `VARCHAR(50)` | Product brand name | 24+ distinct synthetic brands |
| `quantity` | `INTEGER` | Units ordered for this line item | Positive integer (`>= 1`) after cleaning |
| `unit_price` | `DECIMAL(10,2)` | Catalog unit price prior to discount (USD) | Positive decimal after cleaning |
| `discount` | `DECIMAL(4,2)` | Line-item discount fraction (`0.00` to `0.25`) | E.g. `0.15` = 15% off |
| `total_sales` | `DECIMAL(12,2)` | Gross-after-discount line sales before return deduction | Validated as `ROUND(quantity * unit_price * (1 - discount), 2)` |
| `payment_method` | `VARCHAR(30)` | Tender used for the order | `Credit Card`, `Debit Card`, `PayPal`, `Apple Pay`, `Gift Card` |
| `shipping_cost` | `DECIMAL(8,2)` | Order-level shipping fee (USD) | Free (`0.00`) for orders >= `$75` or `Corporate` segment; `$0` if cancelled |
| `shipping_date` | `DATE` | Dispatch date (`YYYY-MM-DD`) | `NULL` for `Cancelled` orders; `>= order_date` for `Completed` |
| `delivery_status` | `VARCHAR(20)` | Delivery state (`Delivered`, `Cancelled`) | Matches `order_status` |
| `return_status` | `VARCHAR(20)` | Line-item return status (`No Return`, `Partial Return`, `Full Return`) | Derived from `return_quantity` vs `quantity` |
| `return_quantity` | `INTEGER` | Number of units returned (`0 <= return_quantity <= quantity`) | `0` for non-returned items and cancelled orders |
| `return_date` | `DATE` | Date return was processed | `NULL` if `return_quantity = 0`; otherwise `>= shipping_date` |
| `return_reason` | `VARCHAR(60)` | Categorized return reason | `Size/Fit Issue`, `Defective/Damaged`, `Changed Mind`, `Not as Described`, `Wrong Item Shipped`, or `NULL` |

---

## 3. Normalized Target Tables (`data/processed/`)

1. **`customers.csv`** — 1 row per unique `customer_id`
2. **`products.csv`** — 1 row per unique `product_id`
3. **`orders.csv`** — 1 row per unique `order_id` (order header attributes + `shipping_cost`)
4. **`order_items.csv`** — 1 row per unique `order_item_id` (line-item quantities, prices, discounts, net line sales)
5. **`returns.csv`** — 1 row per returned line item (`return_id`, `order_id`, `order_item_id`, `product_id`, `return_quantity`, `return_amount`, `return_date`, `return_reason`)
