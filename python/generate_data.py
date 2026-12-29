
import argparse
import json
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np


PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_DIR / "data" / "source"
INCREMENTAL_DIR = PROJECT_DIR / "data" / "incremental"

CITIES = [
    "Kollam", "Kochi", "Trivandrum", "Calicut",
    "Bangalore", "Chennai", "Mumbai", "Delhi"
]

REGION_MAP = {
    "Kollam": "South",
    "Kochi": "South",
    "Trivandrum": "South",
    "Calicut": "North",
    "Bangalore": "South",
    "Chennai": "South",
    "Mumbai": "West",
    "Delhi": "North"
}


def get_next_order_number(old_orders):
    """Find the next order ID across source and previous batches."""

    order_numbers = (
        old_orders["order_id"]
        .astype("string")
        .str.extract(r"(\d+)$")[0]
        .dropna()
        .astype(int)
    )

    max_order_number = (
        int(order_numbers.max())
        if not order_numbers.empty else 0
    )

    if INCREMENTAL_DIR.exists():
        for batch_folder in INCREMENTAL_DIR.iterdir():

            orders_file = batch_folder / "orders.csv"

            if not orders_file.exists():
                continue

            previous_orders = pd.read_csv(
                orders_file,
                usecols=["order_id"],
                dtype="string"
            )

            previous_numbers = (
                previous_orders["order_id"]
                .str.extract(r"(\d+)$")[0]
                .dropna()
                .astype(int)
            )

            if not previous_numbers.empty:
                max_order_number = max(
                    max_order_number,
                    int(previous_numbers.max())
                )

    return max_order_number + 1


def check_date_not_used(change_date):
    """Prevent duplicate incremental batches for the same date."""

    if not INCREMENTAL_DIR.exists():
        return

    for batch_folder in INCREMENTAL_DIR.iterdir():

        manifest_path = batch_folder / "_manifest.json"

        if not manifest_path.exists():
            continue

        with open(manifest_path, "r", encoding="utf-8") as file:
            manifest = json.load(file)

        if manifest.get("change_date") == str(change_date):
            raise ValueError(
                f"An incremental batch already exists for "
                f"{change_date}. Use a new date."
            )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--incremental",
        action="store_true"
    )

    parser.add_argument(
        "--date",
        required=True
    )

    args = parser.parse_args()

    if not args.incremental:
        raise ValueError(
            "Use --incremental to generate incremental data."
        )

    change_date = pd.to_datetime(
        args.date,
        errors="raise"
    ).date()

    # Ensure all source files exist
    required_files = [
        "customers.csv",
        "products.csv",
        "stores.csv",
        "orders.csv"
    ]

    for filename in required_files:
        if not (SOURCE_DIR / filename).exists():
            raise FileNotFoundError(
                f"Missing source file: {filename}"
            )

    # Prevent reusing an existing incremental date
    check_date_not_used(change_date)

    # Reproducible random generator
    rng = np.random.default_rng(
        int(change_date.strftime("%Y%m%d"))
    )

    # Read source master data
    customers = pd.read_csv(
        SOURCE_DIR / "customers.csv"
    )

    products = pd.read_csv(
        SOURCE_DIR / "products.csv"
    )

    stores = pd.read_csv(
        SOURCE_DIR / "stores.csv"
    )

    old_orders = pd.read_csv(
        SOURCE_DIR / "orders.csv"
    )

    # Check minimum data availability
    if len(customers) < 200:
        raise ValueError(
            "At least 200 customers are required."
        )

    if len(products) < 2:
        raise ValueError(
            "At least 2 products are required."
        )

    if stores.empty:
        raise ValueError(
            "No stores available."
        )

    # =====================================
    # 1. GENERATE CUSTOMER CHANGES
    # =====================================

    print("\nGenerating customer changes...")

    changed_customers = customers.sample(
        n=200,
        random_state=int(
            change_date.strftime("%Y%m%d")
        )
    ).copy()

    for index in changed_customers.index:

        old_city = changed_customers.loc[
            index, "city"
        ]

        possible_cities = [
            city for city in CITIES
            if city != old_city
        ]

        new_city = rng.choice(possible_cities)

        changed_customers.loc[index, "city"] = new_city

        changed_customers.loc[index, "region"] = (
            REGION_MAP[new_city]
        )

    # Prepare updated master data in memory
    customer_updates = changed_customers.set_index(
        "customer_id"
    )

    updated_customers = customers.set_index(
        "customer_id"
    )

    updated_customers.update(
        customer_updates[["city", "region"]]
    )

    updated_customers = updated_customers.reset_index()

    # =====================================
    # 2. GENERATE NEW ORDERS
    # =====================================

    print("Generating new orders...")

    next_order_number = get_next_order_number(
        old_orders
    )

    number_of_orders = 1000

    new_orders = pd.DataFrame({
        "order_id": [
            f"ORD{i:07d}"
            for i in range(
                next_order_number,
                next_order_number + number_of_orders
            )
        ],

        "customer_id": rng.choice(
            customers["customer_id"].to_numpy(),
            number_of_orders
        ),

        "store_id": rng.choice(
            stores["store_id"].to_numpy(),
            number_of_orders
        ),

        "order_date": str(change_date),

        "channel": rng.choice(
            ["Online", "In-Store"],
            number_of_orders
        )
    })

    # =====================================
    # 3. GENERATE SALES DETAILS
    # =====================================

    print("Generating sales details...")

    sales_rows = []

    for _, order in new_orders.iterrows():

        selected_products = products.sample(
            n=2,
            random_state=int(
                rng.integers(0, 2**31 - 1)
            )
        )

        for line_id, (_, product) in enumerate(
            selected_products.iterrows(),
            start=1
        ):

            quantity = int(
                rng.integers(1, 6)
            )

            sales_rows.append({
                "order_id": order["order_id"],
                "line_id": line_id,
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": product["unit_price"],
                "unit_cost": product["unit_cost"],
                "discount_pct": float(
                    rng.choice(
                        [0, 0.05, 0.10, 0.15]
                    )
                )
            })

    new_sales = pd.DataFrame(sales_rows)

    # =====================================
    # 4. CREATE INCREMENTAL BATCH
    # =====================================

    print("Creating incremental batch...")

    batch_id = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_incremental"
    )

    batch_dir = INCREMENTAL_DIR / batch_id

    batch_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    # Save incremental CSV files
    changed_customers.to_csv(
        batch_dir / "customers.csv",
        index=False
    )

    new_orders.to_csv(
        batch_dir / "orders.csv",
        index=False
    )

    new_sales.to_csv(
        batch_dir / "sales_details.csv",
        index=False
    )

    # =====================================
    # 5. CREATE MANIFEST
    # =====================================

    manifest = {
        "batch_id": batch_id,
        "mode": "incremental",
        "change_date": str(change_date),
        "created_at": datetime.now().isoformat(),

        "row_counts": {
            "customers": len(changed_customers),
            "orders": len(new_orders),
            "sales_details": len(new_sales)
        }
    }

    with open(
        batch_dir / "_manifest.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4
        )

    # =====================================
    # 6. UPDATE CUSTOMER MASTER
    # =====================================

    updated_customers.to_csv(
        SOURCE_DIR / "customers.csv",
        index=False
    )

    # =====================================
    # 7. FINAL RESULT
    # =====================================

    print("\n" + "=" * 45)
    print("INCREMENTAL DATA GENERATED SUCCESSFULLY")
    print("=" * 45)

    print("Batch ID:", batch_id)
    print("Change date:", change_date)

    print(
        "Changed customers:",
        len(changed_customers)
    )

    print(
        "New orders:",
        len(new_orders)
    )

    print(
        "New sales rows:",
        len(new_sales)
    )

    print("Batch folder:", batch_dir)


if __name__ == "__main__":
    main()
