# BrightCart – Data Quality Report

## 1. Introduction

This report describes the data quality checks performed in the BrightCart retail data engineering pipeline. The Silver layer validates source records, removes duplicates and separates invalid records into quarantine.

## 2. Initial Source Data

| Dataset | Generated rows |
|---|---:|
| Customers | 50,000 |
| Products | 1,000 |
| Stores | 25 |
| Orders | 400,000 |
| Sales details | 1,005,000 |

The sales details include 1,000,000 original records and 5,000 injected duplicate records.

## 3. Data Quality Issues Identified

The initial Silver processing identified:

| Dataset | Clean rows | Quarantined rows |
|---|---:|---:|
| Customers | 50,000 | 0 |
| Products | 1,000 | 0 |
| Stores | 25 | 0 |
| Orders | 399,900 | 100 |
| Sales details | 999,603 | 397 |

The 5,000 duplicate sales records were removed during deduplication.

## 4. Validation Rules

The pipeline checks:

- Required customer and product identifiers.
- Valid store and customer references.
- Positive sales quantities.
- Duplicate sales records.
- Valid data types and required values.

Invalid records are separated into quarantine with reasons for rejection.

## 5. Incremental Batch Validation

### Batch 1

- Customers changed: 200
- Orders generated: 1,000
- Sales lines generated: 2,000
- Total incremental rows: 3,200
- Clean rows: 3,200
- Quarantined rows: 0
- Reconciliation: PASS

### Batch 2

- Customers changed: 200
- Orders generated: 1,000
- Sales lines generated: 2,000
- Total incremental rows: 3,200
- Clean rows: 3,200
- Quarantined rows: 0
- Reconciliation: PASS

## 6. Gold Layer Validation

After the second incremental batch:

| Table | Total rows |
|---|---:|
| DIM_CUSTOMER | 50,400 |
| DIM_PRODUCT | 1,000 |
| DIM_STORE | 25 |
| DIM_DATE | 1,461 |
| FACT_SALES | 1,003,603 |

## 7. SCD Type 2 Validation

- Total customer versions: 50,400
- Current customer records: 50,000
- Historical customer versions: 400

This confirms that customer changes are preserved as historical versions.

## 8. Idempot