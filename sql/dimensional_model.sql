
-- ==========================================
-- BRIGHTCART GOLD DIMENSIONAL MODEL
-- STAR SCHEMA
-- ==========================================

CREATE SCHEMA IF NOT EXISTS gold;


-- ==========================================
-- 1. DIM_CUSTOMER
-- SCD TYPE 2
-- ==========================================

CREATE TABLE IF NOT EXISTS gold.dim_customer (

    customer_sk BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    customer_id VARCHAR(30) NOT NULL,

    full_name VARCHAR(150),

    email VARCHAR(200),

    city VARCHAR(100),

    region VARCHAR(50),

    segment VARCHAR(50),

    effective_from DATE NOT NULL,

    effective_to DATE NOT NULL,

    is_current BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT chk_customer_dates
        CHECK (effective_to >= effective_from)

);

CREATE UNIQUE INDEX IF NOT EXISTS
    uq_dim_customer_current
ON gold.dim_customer(customer_id)
WHERE is_current = TRUE;


-- ==========================================
-- 2. DIM_PRODUCT
-- ==========================================

CREATE TABLE IF NOT EXISTS gold.dim_product (

    product_sk BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    product_id VARCHAR(30) NOT NULL UNIQUE,

    product_name VARCHAR(150),

    category VARCHAR(100),

    sub_category VARCHAR(100),

    brand VARCHAR(100),

    unit_price NUMERIC(12,2),

    unit_cost NUMERIC(12,2)

);


-- ==========================================
-- 3. DIM_STORE
-- ==========================================

CREATE TABLE IF NOT EXISTS gold.dim_store (

    store_sk BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    store_id VARCHAR(30) NOT NULL UNIQUE,

    store_name VARCHAR(150),

    city VARCHAR(100),

    region VARCHAR(50),

    store_type VARCHAR(50),

    opened_date DATE

);


-- ==========================================
-- 4. DIM_DATE
-- ==========================================

CREATE TABLE IF NOT EXISTS gold.dim_date (

    date_key INTEGER PRIMARY KEY,

    full_date DATE NOT NULL UNIQUE,

    day_number INTEGER,

    day_name VARCHAR(20),

    month_number INTEGER,

    month_name VARCHAR(20),

    quarter_number INTEGER,

    year_number INTEGER,

    week_number INTEGER,

    is_weekend BOOLEAN

);


-- ==========================================
-- 5. FACT_SALES
-- GRAIN: ONE ROW PER ORDER LINE
-- ==========================================

CREATE TABLE IF NOT EXISTS gold.fact_sales (

    sales_sk BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    order_id VARCHAR(30) NOT NULL,

    line_id INTEGER NOT NULL,

    customer_sk BIGINT NOT NULL,

    product_sk BIGINT NOT NULL,

    store_sk BIGINT NOT NULL,

    date_key INTEGER NOT NULL,

    quantity INTEGER NOT NULL,

    unit_price NUMERIC(12,2) NOT NULL,

    unit_cost NUMERIC(12,2) NOT NULL,

    discount_pct NUMERIC(5,4) NOT NULL,

    gross_sales NUMERIC(14,2) NOT NULL,

    discount_amount NUMERIC(14,2) NOT NULL,

    net_sales NUMERIC(14,2) NOT NULL,

    cost_amount NUMERIC(14,2) NOT NULL,

    profit NUMERIC(14,2) NOT NULL,

    channel VARCHAR(30),

    CONSTRAINT uq_fact_order_line
        UNIQUE (order_id, line_id),

    CONSTRAINT fk_fact_customer
        FOREIGN KEY (customer_sk)
        REFERENCES gold.dim_customer(customer_sk),

    CONSTRAINT fk_fact_product
        FOREIGN KEY (product_sk)
        REFERENCES gold.dim_product(product_sk),

    CONSTRAINT fk_fact_store
        FOREIGN KEY (store_sk)
        REFERENCES gold.dim_store(store_sk),

    CONSTRAINT fk_fact_date
        FOREIGN KEY (date_key)
        REFERENCES gold.dim_date(date_key),

    CONSTRAINT chk_fact_quantity
        CHECK (quantity > 0)

);


-- ==========================================
-- VERIFY GOLD TABLES
-- ==========================================

SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_schema = 'gold'
ORDER BY table_name;
