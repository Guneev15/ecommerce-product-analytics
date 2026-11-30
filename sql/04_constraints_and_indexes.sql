-- ============================================================================
-- 04_constraints_and_indexes.sql
-- Purpose: Add analytical performance indexes and integrity checks.
-- ============================================================================

-- Customers indexes
CREATE INDEX IF NOT EXISTS idx_customers_segment      ON customers(customer_segment);
CREATE INDEX IF NOT EXISTS idx_customers_location     ON customers(location);
CREATE INDEX IF NOT EXISTS idx_customers_reg_date     ON customers(registration_date);

-- Products indexes
CREATE INDEX IF NOT EXISTS idx_products_category      ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_subcategory   ON products(subcategory);
CREATE INDEX IF NOT EXISTS idx_products_brand         ON products(brand);

-- Orders indexes
CREATE INDEX IF NOT EXISTS idx_orders_customer_id     ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_order_date      ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_status          ON orders(order_status);
CREATE INDEX IF NOT EXISTS idx_orders_cust_date       ON orders(customer_id, order_date);

-- Order Items indexes
CREATE INDEX IF NOT EXISTS idx_order_items_order_id   ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product_id ON order_items(product_id);

-- Returns indexes
CREATE INDEX IF NOT EXISTS idx_returns_order_id       ON returns(order_id);
CREATE INDEX IF NOT EXISTS idx_returns_product_id     ON returns(product_id);
CREATE INDEX IF NOT EXISTS idx_returns_order_item_id  ON returns(order_item_id);
CREATE INDEX IF NOT EXISTS idx_returns_date           ON returns(return_date);
