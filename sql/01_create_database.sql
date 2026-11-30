-- ============================================================================
-- 01_create_database.sql
-- Target RDBMS: PostgreSQL 15+ (local analytical execution also via SQLite 3.45+)
-- Purpose: Initialize the E-Commerce Product Analytics database.
-- ============================================================================

-- Run as superuser / postgres role:
DROP DATABASE IF EXISTS ecommerce_analytics;

CREATE DATABASE ecommerce_analytics
    WITH
    OWNER = postgres
    ENCODING = 'UTF8'
    LC_COLLATE = 'en_US.UTF-8'
    LC_CTYPE = 'en_US.UTF-8'
    TEMPLATE = template0;

COMMENT ON DATABASE ecommerce_analytics IS
    'NovaCart Retail E-Commerce Product Analytics: Customer Behaviour, Retention & Revenue Intelligence';
