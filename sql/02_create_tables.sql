-- ============================================================================
-- 02_create_tables.sql
-- Purpose: Define normalized 3NF relational tables for e-commerce analytics.
-- ============================================================================

DROP TABLE IF EXISTS returns CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- 1. Customers Dimension
CREATE TABLE customers (
    customer_id        VARCHAR(20)  PRIMARY KEY,
    customer_name      VARCHAR(100) NOT NULL,
    location           VARCHAR(60)  NOT NULL,
    registration_date  DATE         NOT NULL,
    customer_segment   VARCHAR(30)  NOT NULL
);

-- 2. Products Dimension
CREATE TABLE products (
    product_id         VARCHAR(20)    PRIMARY KEY,
    product_name       VARCHAR(150)   NOT NULL,
    category           VARCHAR(50)    NOT NULL,
    subcategory        VARCHAR(60)    NOT NULL,
    brand              VARCHAR(50)    NOT NULL,
    unit_price         NUMERIC(10, 2) NOT NULL CHECK (unit_price > 0)
);

-- 3. Orders Fact Header
CREATE TABLE orders (
    order_id           VARCHAR(20)   PRIMARY KEY,
    customer_id        VARCHAR(20)   NOT NULL REFERENCES customers(customer_id),
    order_date         DATE          NOT NULL,
    order_status       VARCHAR(20)   NOT NULL CHECK (order_status IN ('Completed', 'Cancelled')),
    payment_method     VARCHAR(30)   NOT NULL,
    shipping_cost      NUMERIC(8, 2) NOT NULL CHECK (shipping_cost >= 0),
    shipping_date      DATE          NULL,
    delivery_status    VARCHAR(20)   NOT NULL CHECK (delivery_status IN ('Delivered', 'Cancelled'))
);

-- 4. Order Line Items Fact
CREATE TABLE order_items (
    order_item_id      VARCHAR(20)    PRIMARY KEY,
    order_id           VARCHAR(20)    NOT NULL REFERENCES orders(order_id),
    product_id         VARCHAR(20)    NOT NULL REFERENCES products(product_id),
    quantity           INTEGER        NOT NULL CHECK (quantity > 0),
    unit_price         NUMERIC(10, 2) NOT NULL CHECK (unit_price > 0),
    discount           NUMERIC(4, 2)  NOT NULL CHECK (discount >= 0 AND discount <= 1),
    total_sales        NUMERIC(12, 2) NOT NULL CHECK (total_sales >= 0),
    net_sales          NUMERIC(12, 2) NOT NULL CHECK (net_sales >= 0)
);

-- 5. Returns Fact
CREATE TABLE returns (
    return_id          VARCHAR(20)    PRIMARY KEY,
    order_id           VARCHAR(20)    NOT NULL REFERENCES orders(order_id),
    order_item_id      VARCHAR(20)    NOT NULL REFERENCES order_items(order_item_id),
    product_id         VARCHAR(20)    NOT NULL REFERENCES products(product_id),
    return_quantity    INTEGER        NOT NULL CHECK (return_quantity > 0),
    return_amount      NUMERIC(12, 2) NOT NULL CHECK (return_amount >= 0),
    return_status      VARCHAR(20)    NOT NULL CHECK (return_status IN ('Partial Return', 'Full Return')),
    return_date        DATE           NOT NULL,
    return_reason      VARCHAR(60)    NOT NULL
);
