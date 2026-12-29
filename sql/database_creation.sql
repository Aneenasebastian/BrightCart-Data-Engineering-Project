
-- ==========================================
-- BRIGHTCART DATA PLATFORM
-- Database Schema Creation
-- ==========================================

-- Create staging schema
CREATE SCHEMA IF NOT EXISTS staging;

-- Create gold schema
CREATE SCHEMA IF NOT EXISTS gold;

-- Create audit schema
CREATE SCHEMA IF NOT EXISTS audit;

-- Verify schemas
SELECT schema_name
FROM information_schema.schemata
WHERE schema_name IN ('staging', 'gold', 'audit')
ORDER BY schema_name;
