# BrightCart – Data Engineering Project

## 1. Project Overview

BrightCart is an end-to-end retail data engineering and business intelligence project. It processes retail sales data through a structured data pipeline and provides business insights using Power BI.

The project uses Python, PostgreSQL and Power BI to demonstrate data generation, data ingestion, data cleaning, dimensional modelling, incremental processing and reporting.

## 2. Project Objectives

- Build an automated retail data pipeline.
- Generate realistic retail datasets.
- Implement Bronze, Silver and Gold data layers.
- Perform data cleaning and validation.
- Handle rejected and duplicate records.
- Implement incremental data loading.
- Maintain customer history using SCD Type 2.
- Build a PostgreSQL star schema.
- Develop an interactive Power BI dashboard.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data generation and pipeline processing |
| Pandas | Data manipulation |
| NumPy | Data generation |
| PostgreSQL | Database and Gold warehouse |
| SQL | Data transformation and modelling |
| Parquet | Silver-layer storage |
| Power BI | Business intelligence dashboard |
| Git and GitHub | Version control |

## 4. Data Pipeline Architecture

The project follows a Medallion Architecture:

1. **Source:** Generates customers, products, stores, orders and sales details.
2. **Bronze:** Stores unchanged copies of source data.
3. **Silver:** Cleans, validates, deduplicates and separates rejected records.
4. **Gold:** Stores business-ready fact and dimension tables in PostgreSQL.
5. **Audit:** Tracks pipeline execution and status.
6. **Power BI:** Connects to Gold tables for reporting.

## 5. Data Model

The Gold layer uses a star schema.

**Fact table:**
- FACT_SALES

**Dimension tables:**
- DIM_CUSTOMER
- DIM_PRODUCT
- DIM_STORE
- DIM_DATE

The fact table stores sales at the order-line level.

## 6. Data Quality

The pipeline performs data quality checks, including:

- Missing customer and product references.
- Invalid quantities.
- Duplicate sales records.
- Invalid references.
- Data validation and reconciliation.

Rejected records are stored separately in quarantine for inspection.

## 7. Incremental Processing

The pipeline supports incremental data processing.

It processes newly generated customer changes, orders and sales details without reloading the entire dataset.

Customer history is maintained using Slowly Changing Dimension Type 2 (SCD Type 2).

Idempotency checks help prevent duplicate fact records during reruns.

## 8. Power BI Dashboard

The BrightCart dashboard contains three pages:

### Page 1 – Executive Summary
- Total Revenue
- Total Profit
- Total Orders
- Average Order Value
- Profit Margin %
- Monthly Revenue Trend
- Revenue by Channel

### Page 2 – Products and Discounts
- Top 10 Products by Revenue
- Top 10 Products by Profit
- Revenue and Profit by Category
- Revenue by Discount Level
- Profit Margin by Discount Level
- Discount analysis conclusion

### Page 3 – Customers and Stores
- Revenue by Region and City
- Store Ranking by Revenue
- Top 10 Customers by Lifetime Revenue
- Customer Purchase Frequency
- New Customers per Month

The report includes date, region and product category slicers.

## 9. Conclusion

BrightCart demonstrates an end-to-end data engineering workflow, from source data generation to business intelligence reporting. It combines data processing, database design, data quality management, incremental loading and interactive visual analytics.