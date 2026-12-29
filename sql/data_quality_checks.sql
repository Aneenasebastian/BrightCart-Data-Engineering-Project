
-- ==========================================
-- BRIGHTCART DATA QUALITY CHECKS
-- ==========================================

-- 1. Check missing customer IDs in orders

SELECT COUNT(*) AS missing_customer_ids
FROM staging.orders
WHERE customer_id IS NULL;


-- 2. Check missing product IDs in sales

SELECT COUNT(*) AS missing_product_ids
FROM staging.sales_details
WHERE product_id IS NULL;


-- 3. Check invalid quantities

SELECT COUNT(*) AS invalid_quantities
FROM staging.sales_details
WHERE quantity IS NULL
   OR quantity::INTEGER <= 0;


-- 4. Find duplicate sales records

SELECT SUM(duplicate_count - 1) AS extra_duplicate_rows
FROM (
    SELECT COUNT(*) AS duplicate_count
    FROM staging.sales_details
    GROUP BY
        order_id,
        product_id,
        quantity,
        line_id,
        unit_price,
        unit_cost,
        discount_pct
    HAVING COUNT(*) > 1
) AS duplicates;


-- 5. Check missing order IDs

SELECT COUNT(*) AS missing_order_ids
FROM staging.sales_details
WHERE order_id IS NULL;


-- 6. Check missing customer information

SELECT COUNT(*) AS missing_customer_emails
FROM staging.customers
WHERE email IS NULL OR email = '';
