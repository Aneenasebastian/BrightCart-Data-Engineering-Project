
-- ==========================================
-- BRIGHTCART STAGING TABLES
-- ==========================================

CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id TEXT,
    full_name TEXT,
    email TEXT,
    city TEXT,
    region TEXT,
    segment TEXT,
    registration_date TEXT
);

CREATE TABLE IF NOT EXISTS staging.products (
    product_id TEXT,
    product_name TEXT,
    category TEXT,
    sub_category TEXT,
    brand TEXT,
    unit_price TEXT,
    unit_cost TEXT
);

CREATE TABLE IF NOT EXISTS staging.stores (
    store_id TEXT,
    store_name TEXT,
    city TEXT,
    store_type TEXT,
    opened_date TEXT,
    region TEXT
);

CREATE TABLE IF NOT EXISTS staging.orders (
    order_id TEXT,
    customer_id TEXT,
    store_id TEXT,
    order_date TEXT,
    channel TEXT
);

CREATE TABLE IF NOT EXISTS staging.sales_details (
    order_id TEXT,
    product_id TEXT,
    quantity TEXT,
    line_id TEXT,
    unit_price TEXT,
    unit_cost TEXT,
    discount_pct TEXT
);
