
import json
from pathlib import Path

import pandas as pd
from psycopg2.extras import execute_values
from db import get_connection


PROJECT_DIR = Path(__file__).resolve().parent.parent
SILVER_DIR = PROJECT_DIR / "data" / "silver"

PAGE_SIZE = 5000


def clean_value(value):
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    return value


def insert_in_batches(cursor, sql, records):
    for start in range(0, len(records), PAGE_SIZE):
        execute_values(
            cursor,
            sql,
            records[start:start + PAGE_SIZE],
            page_size=PAGE_SIZE
        )


def find_latest_batch():
    batches = sorted(
        [p for p in SILVER_DIR.iterdir() if p.is_dir()]
    )

    for batch in reversed(batches):
        manifest_path = batch / "_manifest.json"

        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as file:
                manifest = json.load(file)

            if manifest.get("mode") == "incremental":
                return batch, manifest

    raise FileNotFoundError(
        "No incremental Silver batch found."
    )


def read_silver_file(batch_dir, filename):
    path = batch_dir / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Silver file missing: {path}"
        )

    df = pd.read_parquet(path)

    print(f"Read {filename}: {len(df):,} rows")

    return df


def load_customer_changes(cursor, batch_dir, change_date):
    print("\nUpdating DIM_CUSTOMER using SCD Type 2...")

    customers = read_silver_file(
        batch_dir, "customers.parquet"
    )

    changed_count = 0
    unchanged_count = 0

    for row in customers.itertuples(index=False):

        customer_id = clean_value(row.customer_id)

        cursor.execute("""
            SELECT customer_sk, city, region
            FROM gold.dim_customer
            WHERE customer_id = %s
              AND is_current = TRUE
            FOR UPDATE
        """, (customer_id,))

        current = cursor.fetchone()

        if current is None:
            raise ValueError(
                f"Customer not found in Gold: {customer_id}"
            )

        old_sk, old_city, old_region = current

        new_city = clean_value(row.city)
        new_region = clean_value(row.region)

        if old_city == new_city and old_region == new_region:
            unchanged_count += 1
            continue

        # Close the previous customer version
        cursor.execute("""
            UPDATE gold.dim_customer
            SET effective_to = %s::date - INTERVAL '1 day',
                is_current = FALSE
            WHERE customer_sk = %s
              AND is_current = TRUE
        """, (change_date, old_sk))

        # Insert the new current customer version
        cursor.execute("""
            INSERT INTO gold.dim_customer (
                customer_id,
                full_name,
                email,
                city,
                region,
                segment,
                effective_from,
                effective_to,
                is_current
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, '9999-12-31', TRUE
            )
        """, (
            customer_id,
            clean_value(row.full_name),
            clean_value(row.email),
            new_city,
            new_region,
            clean_value(row.segment),
            change_date
        ))

        changed_count += 1

    print("Customer versions changed:", changed_count)
    print("Customer versions unchanged:", unchanged_count)


def load_incremental_facts(cursor, batch_dir):
    print("\nLoading incremental FACT_SALES...")

    sales = read_silver_file(
        batch_dir, "sales_details.parquet"
    )

    orders = read_silver_file(
        batch_dir, "orders.parquet"
    )

    fact = sales.merge(
        orders[
            [
                "order_id",
                "customer_id",
                "store_id",
                "order_date",
                "channel"
            ]
        ],
        on="order_id",
        how="inner",
        validate="many_to_one"
    )

    if len(fact) != len(sales):
        raise ValueError(
            "Some sales rows do not match an order."
        )

    fact["order_date"] = pd.to_datetime(
        fact["order_date"], errors="raise"
    )

    # Retrieve all customer history versions
    cursor.execute("""
        SELECT customer_id, customer_sk,
               effective_from, effective_to
        FROM gold.dim_customer
    """)

    customer_history = pd.DataFrame(
        cursor.fetchall(),
        columns=[
            "customer_id",
            "customer_sk",
            "effective_from",
            "effective_to"
        ]
    )

    customer_history["effective_from"] = pd.to_datetime(
        customer_history["effective_from"]
    )

    customer_history["effective_to"] = pd.to_datetime(
        customer_history["effective_to"]
    )

    # Match each order to the customer version valid on its date
    fact = fact.reset_index(drop=True)
    fact["_row_id"] = fact.index

    customer_match = fact[
        ["_row_id", "customer_id", "order_date"]
    ].merge(
        customer_history,
        on="customer_id",
        how="left"
    )

    customer_match = customer_match[
        (customer_match["order_date"] >=
         customer_match["effective_from"])
        &
        (customer_match["order_date"] <=
         customer_match["effective_to"])
    ]

    if customer_match["_row_id"].duplicated().any():
        raise ValueError(
            "More than one customer version matched an order."
        )

    if len(customer_match) != len(fact):
        raise ValueError(
            "A customer version could not be found for an order date."
        )

    customer_keys = customer_match.set_index(
        "_row_id"
    )["customer_sk"]

    fact["customer_sk"] = fact["_row_id"].map(
        customer_keys
    )

    # Product surrogate keys
    cursor.execute("""
        SELECT product_id, product_sk
        FROM gold.dim_product
    """)

    product_keys = dict(cursor.fetchall())

    fact["product_sk"] = fact["product_id"].map(
        product_keys
    )

    # Store surrogate keys
    cursor.execute("""
        SELECT store_id, store_sk
        FROM gold.dim_store
    """)

    store_keys = dict(cursor.fetchall())

    fact["store_sk"] = fact["store_id"].map(
        store_keys
    )

    key_columns = [
        "customer_sk",
        "product_sk",
        "store_sk"
    ]

    if fact[key_columns].isna().any().any():
        raise ValueError(
            "A dimension surrogate key is missing."
        )

    # Date keys
    fact["date_key"] = (
        fact["order_date"].dt.strftime("%Y%m%d").astype("int64")
    )

    cursor.execute("""
        SELECT date_key
        FROM gold.dim_date
    """)

    valid_dates = {
        row[0] for row in cursor.fetchall()
    }

    if not fact["date_key"].isin(valid_dates).all():
        raise ValueError(
            "Some sales dates are missing from DIM_DATE."
        )

    # Calculate sales values
    fact["gross_sales"] = (
        fact["quantity"] * fact["unit_price"]
    ).round(2)

    fact["discount_amount"] = (
        fact["gross_sales"] * fact["discount_pct"]
    ).round(2)

    fact["net_sales"] = (
        fact["gross_sales"] - fact["discount_amount"]
    ).round(2)

    fact["cost_amount"] = (
        fact["quantity"] * fact["unit_cost"]
    ).round(2)

    fact["profit"] = (
        fact["net_sales"] - fact["cost_amount"]
    ).round(2)

    columns = [
        "order_id",
        "line_id",
        "customer_sk",
        "product_sk",
        "store_sk",
        "date_key",
        "quantity",
        "unit_price",
        "unit_cost",
        "discount_pct",
        "gross_sales",
        "discount_amount",
        "net_sales",
        "cost_amount",
        "profit",
        "channel"
    ]

    records = [
        tuple(clean_value(value) for value in row)
        for row in fact[columns].itertuples(
            index=False, name=None
        )
    ]

    sql = """
        INSERT INTO gold.fact_sales (
            order_id,
            line_id,
            customer_sk,
            product_sk,
            store_sk,
            date_key,
            quantity,
            unit_price,
            unit_cost,
            discount_pct,
            gross_sales,
            discount_amount,
            net_sales,
            cost_amount,
            profit,
            channel
        )
        VALUES %s
        ON CONFLICT (order_id, line_id)
        DO NOTHING
    """

    insert_in_batches(cursor, sql, records)

    print("Fact records processed:", len(records))


def silver_to_gold():
    print("\n" + "=" * 50)
    print("BRIGHTCART INCREMENTAL GOLD LOADING")
    print("=" * 50)

    connection = None
    cursor = None

    try:
        batch_dir, manifest = find_latest_batch()

        batch_id = batch_dir.name
        change_date = manifest.get("change_date")

        if not change_date:
            raise ValueError(
                "Change date missing from Silver manifest."
            )

        print("Silver batch ID:", batch_id)
        print("Change date:", change_date)

        connection = get_connection()
        cursor = connection.cursor()

        load_customer_changes(
            cursor, batch_dir, change_date
        )

        load_incremental_facts(
            cursor, batch_dir
        )

        connection.commit()

        print("\n" + "=" * 50)
        print("INCREMENTAL GOLD LOADING COMPLETED")
        print("=" * 50)

    except Exception as error:
        if connection:
            connection.rollback()

        print("\nGOLD LOADING FAILED")
        print("Error:", error)

        raise

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    silver_to_gold()
