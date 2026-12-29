
import json
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent.parent

BRONZE_DIR = PROJECT_DIR / "data" / "bronze"
SILVER_DIR = PROJECT_DIR / "data" / "silver"
QUARANTINE_DIR = PROJECT_DIR / "data" / "quarantine"
SOURCE_DIR = PROJECT_DIR / "data" / "source"


def find_latest_batch():
    batches = sorted(
        [p for p in BRONZE_DIR.iterdir() if p.is_dir()]
    )

    if not batches:
        raise FileNotFoundError("No Bronze batch found!")

    return batches[-1]


def validate_data(df, rules):
    reasons = pd.Series("", index=df.index, dtype="string")

    for reason, condition in rules:
        condition = condition.fillna(False)

        for index in df.index[condition]:
            if reasons.loc[index]:
                reasons.loc[index] += "; " + reason
            else:
                reasons.loc[index] = reason

    rejected = df.loc[reasons != ""].copy()
    rejected["reject_reason"] = reasons.loc[reasons != ""]

    clean = df.loc[reasons == ""].copy()

    return clean, rejected


def read_master_ids(filename, column):
    path = SOURCE_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Master file missing: {path}")

    master = pd.read_csv(path, dtype="string")
    return set(master[column].dropna())


def bronze_to_silver():
    print("\nBRIGHTCART BRONZE TO SILVER")
    print("=" * 45)

    batch_dir = find_latest_batch()
    batch_id = batch_dir.name

    silver_batch = SILVER_DIR / batch_id
    quarantine_batch = QUARANTINE_DIR / batch_id

    silver_batch.mkdir(parents=True, exist_ok=True)
    quarantine_batch.mkdir(parents=True, exist_ok=True)

    with open(batch_dir / "_manifest.json", "r", encoding="utf-8") as file:
        manifest = json.load(file)

    mode = manifest.get("mode", "full")
    ingested_at = manifest["ingested_at"]

    print("Batch ID:", batch_id)
    print("Mode:", mode)

    # Read only files actually present in this Bronze batch
    filenames = [
        "customers.csv",
        "products.csv",
        "stores.csv",
        "orders.csv",
        "sales_details.csv"
    ]

    raw_data = {}
    source_counts = {}
    removed_duplicates = {}

    for filename in filenames:
        file_path = batch_dir / filename

        if not file_path.exists():
            continue

        print(f"\nReading {filename}...")

        df = pd.read_csv(file_path, dtype="string")

        source_counts[filename] = len(df)

        deduplicated = df.drop_duplicates().copy()

        removed_duplicates[filename] = (
            len(df) - len(deduplicated)
        )

        raw_data[filename] = deduplicated

        print("Source rows:", len(df))
        print("Duplicates removed:", removed_duplicates[filename])

    if not raw_data:
        raise ValueError("No CSV files found in Bronze batch.")

    # Existing master IDs are used when a batch contains only changed records
    if mode == "incremental":
        valid_customer_ids = read_master_ids(
            "customers.csv", "customer_id"
        )
        valid_product_ids = read_master_ids(
            "products.csv", "product_id"
        )
        valid_store_ids = read_master_ids(
            "stores.csv", "store_id"
        )
    else:
        valid_customer_ids = set()
        valid_product_ids = set()
        valid_store_ids = set()

    datasets = {}

    # 1. CUSTOMERS
    if "customers.csv" in raw_data:
        print("\nCleaning customers...")

        customers = raw_data["customers.csv"]

        customer_date = pd.to_datetime(
            customers["registration_date"],
            errors="coerce"
        )

        customer_rules = [
            ("Missing customer ID", customers["customer_id"].isna()),
            ("Missing customer name", customers["full_name"].isna()),
            ("Missing customer city", customers["city"].isna()),
            ("Missing customer region", customers["region"].isna()),
            ("Missing customer segment", customers["segment"].isna()),
            ("Invalid registration date", customer_date.isna())
        ]

        customers_clean, customers_rejected = validate_data(
            customers, customer_rules
        )

        customers_clean["registration_date"] = customer_date.loc[
            customers_clean.index
        ]

        if mode != "incremental":
            valid_customer_ids = set(
                customers_clean["customer_id"].dropna()
            )

        datasets["customers.csv"] = (
            customers_clean, customers_rejected
        )

    # 2. PRODUCTS
    if "products.csv" in raw_data:
        print("\nCleaning products...")

        products = raw_data["products.csv"]

        product_price = pd.to_numeric(
            products["unit_price"], errors="coerce"
        )
        product_cost = pd.to_numeric(
            products["unit_cost"], errors="coerce"
        )

        product_rules = [
            ("Missing product ID", products["product_id"].isna()),
            ("Missing product name", products["product_name"].isna()),
            ("Missing product category", products["category"].isna()),
            (
                "Invalid unit price",
                product_price.isna() | (product_price <= 0)
            ),
            (
                "Invalid unit cost",
                product_cost.isna() | (product_cost < 0)
            )
        ]

        products_clean, products_rejected = validate_data(
            products, product_rules
        )

        products_clean["unit_price"] = product_price.loc[
            products_clean.index
        ]
        products_clean["unit_cost"] = product_cost.loc[
            products_clean.index
        ]

        if mode != "incremental":
            valid_product_ids = set(
                products_clean["product_id"].dropna()
            )

        datasets["products.csv"] = (
            products_clean, products_rejected
        )

    # 3. STORES
    if "stores.csv" in raw_data:
        print("\nCleaning stores...")

        stores = raw_data["stores.csv"]

        store_date = pd.to_datetime(
            stores["opened_date"], errors="coerce"
        )

        store_rules = [
            ("Missing store ID", stores["store_id"].isna()),
            ("Missing store name", stores["store_name"].isna()),
            ("Missing store city", stores["city"].isna()),
            ("Missing store region", stores["region"].isna()),
            ("Missing store type", stores["store_type"].isna()),
            ("Invalid opened date", store_date.isna())
        ]

        stores_clean, stores_rejected = validate_data(
            stores, store_rules
        )

        stores_clean["opened_date"] = store_date.loc[
            stores_clean.index
        ]

        if mode != "incremental":
            valid_store_ids = set(
                stores_clean["store_id"].dropna()
            )

        datasets["stores.csv"] = (
            stores_clean, stores_rejected
        )

    # 4. ORDERS
    if "orders.csv" in raw_data:
        print("\nCleaning orders...")

        orders = raw_data["orders.csv"]

        order_date = pd.to_datetime(
            orders["order_date"], errors="coerce"
        )

        order_rules = [
            ("Missing order ID", orders["order_id"].isna()),
            ("Missing customer ID", orders["customer_id"].isna()),
            (
                "Unknown customer ID",
                ~orders["customer_id"].isin(valid_customer_ids)
            ),
            ("Missing store ID", orders["store_id"].isna()),
            (
                "Unknown store ID",
                ~orders["store_id"].isin(valid_store_ids)
            ),
            ("Invalid order date", order_date.isna()),
            ("Missing sales channel", orders["channel"].isna())
        ]

        orders_clean, orders_rejected = validate_data(
            orders, order_rules
        )

        orders_clean["order_date"] = order_date.loc[
            orders_clean.index
        ]

        valid_order_ids = set(
            orders_clean["order_id"].dropna()
        )

        datasets["orders.csv"] = (
            orders_clean, orders_rejected
        )
    else:
        valid_order_ids = set()

    # 5. SALES DETAILS
    if "sales_details.csv" in raw_data:
        print("\nCleaning sales details...")

        sales = raw_data["sales_details.csv"]

        quantity = pd.to_numeric(
            sales["quantity"], errors="coerce"
        )
        unit_price = pd.to_numeric(
            sales["unit_price"], errors="coerce"
        )
        unit_cost = pd.to_numeric(
            sales["unit_cost"], errors="coerce"
        )
        discount = pd.to_numeric(
            sales["discount_pct"], errors="coerce"
        )

        sales_rules = [
            ("Missing order ID", sales["order_id"].isna()),
            (
                "Unknown order ID",
                ~sales["order_id"].isin(valid_order_ids)
            ),
            ("Missing product ID", sales["product_id"].isna()),
            (
                "Unknown product ID",
                ~sales["product_id"].isin(valid_product_ids)
            ),
            (
                "Invalid quantity",
                quantity.isna() | (quantity <= 0)
            ),
            (
                "Invalid unit price",
                unit_price.isna() | (unit_price <= 0)
            ),
            (
                "Invalid unit cost",
                unit_cost.isna() | (unit_cost < 0)
            ),
            (
                "Invalid discount",
                discount.isna() | (discount < 0) | (discount > 1)
            )
        ]

        sales_clean, sales_rejected = validate_data(
            sales, sales_rules
        )

        sales_clean["quantity"] = quantity.loc[
            sales_clean.index
        ].astype("int64")

        sales_clean["unit_price"] = unit_price.loc[
            sales_clean.index
        ]
        sales_clean["unit_cost"] = unit_cost.loc[
            sales_clean.index
        ]
        sales_clean["discount_pct"] = discount.loc[
            sales_clean.index
        ]

        datasets["sales_details.csv"] = (
            sales_clean, sales_rejected
        )

    # SAVE SILVER AND QUARANTINE
    print("\nSaving Silver and Quarantine files...")

    summary = {}

    for filename, (clean, rejected) in datasets.items():
        table_name = filename.replace(".csv", "")

        for dataframe in [clean, rejected]:
            dataframe["source_file"] = filename
            dataframe["batch_id"] = batch_id
            dataframe["ingested_at"] = ingested_at

        clean.to_parquet(
            silver_batch / f"{table_name}.parquet",
            index=False
        )

        rejected.to_parquet(
            quarantine_batch / f"{table_name}.parquet",
            index=False
        )

        source_rows = source_counts[filename]
        duplicate_rows = removed_duplicates[filename]
        silver_rows = len(clean)
        quarantine_rows = len(rejected)

        passed = (
            silver_rows + quarantine_rows + duplicate_rows
            == source_rows
        )

        summary[filename] = {
            "source_rows": source_rows,
            "silver_rows": silver_rows,
            "quarantined_rows": quarantine_rows,
            "removed_duplicates": duplicate_rows,
            "reconciled": passed
        }

        print(f"\n{filename}")
        print("Silver rows:", silver_rows)
        print("Quarantined rows:", quarantine_rows)
        print("Duplicates removed:", duplicate_rows)
        print("Reconciliation:", "PASS" if passed else "FAIL")

    silver_manifest = {
        "project": "BrightCart",
        "batch_id": batch_id,
        "mode": mode,
        "change_date": manifest.get("change_date"),
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary
    }

    with open(
        silver_batch / "_manifest.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(silver_manifest, file, indent=4)

    all_passed = all(
        item["reconciled"] for item in summary.values()
    )

    print("\n" + "=" * 45)
    print("BRIGHTCART SILVER PROCESSING COMPLETED")
    print("=" * 45)
    print("Batch ID:", batch_id)
    print("Mode:", mode)
    print(
        "Reconciliation:",
        "ALL PASSED" if all_passed else "CHECK FAILED"
    )
    print("Silver folder:", silver_batch)
    print("Quarantine folder:", quarantine_batch)

    if not all_passed:
        raise RuntimeError("Some source rows were not reconciled!")


if __name__ == "__main__":
    bronze_to_silver()
