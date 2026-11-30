-- ============================================================================
-- 03_load_data.sql
-- Purpose: Bulk load normalized CSV outputs into PostgreSQL tables.
-- Note: Adjust file paths to your PostgreSQL server's local / container path,
--       or run `python src/build_database.py` for automated local SQLite loading.
-- ============================================================================

-- Using psql \copy (client-side paths relative to repository root):
\copy customers (customer_id, customer_name, location, registration_date, customer_segment)
    FROM 'data/processed/customers.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy products (product_id, product_name, category, subcategory, brand, unit_price)
    FROM 'data/processed/products.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy orders (order_id, customer_id, order_date, order_status, payment_method, shipping_cost, shipping_date, delivery_status)
    FROM 'data/processed/orders.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy order_items (order_item_id, order_id, product_id, quantity, unit_price, discount, total_sales, net_sales)
    FROM 'data/processed/order_items.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy returns (return_id, order_id, order_item_id, product_id, return_quantity, return_amount, return_status, return_date, return_reason)
    FROM 'data/processed/returns.csv' WITH (FORMAT csv, HEADER true, NULL '');
