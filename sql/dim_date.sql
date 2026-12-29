
-- ==========================================
-- BRIGHTCART DATE DIMENSION
-- DATES FROM 2023 TO 2026
-- ==========================================

INSERT INTO gold.dim_date (
    date_key,
    full_date,
    day_number,
    day_name,
    month_number,
    month_name,
    quarter_number,
    year_number,
    week_number,
    is_weekend
)

SELECT
    TO_CHAR(calendar_date, 'YYYYMMDD')::INTEGER,

    calendar_date,

    EXTRACT(DAY FROM calendar_date)::INTEGER,

    TO_CHAR(calendar_date, 'FMDay'),

    EXTRACT(MONTH FROM calendar_date)::INTEGER,

    TO_CHAR(calendar_date, 'FMMonth'),

    EXTRACT(QUARTER FROM calendar_date)::INTEGER,

    EXTRACT(YEAR FROM calendar_date)::INTEGER,

    EXTRACT(WEEK FROM calendar_date)::INTEGER,

    EXTRACT(ISODOW FROM calendar_date)::INTEGER
        IN (6, 7)

FROM generate_series(
    DATE '2023-01-01',
    DATE '2026-12-31',
    INTERVAL '1 day'
) AS calendar_date

ON CONFLICT (date_key) DO NOTHING;


-- ==========================================
-- VERIFY DATE DIMENSION
-- ==========================================

SELECT
    MIN(full_date) AS first_date,
    MAX(full_date) AS last_date,
    COUNT(*) AS total_dates
FROM gold.dim_date;


-- Verify records by year

SELECT
    year_number,
    COUNT(*) AS total_dates
FROM gold.dim_date
GROUP BY year_number
ORDER BY year_number;
