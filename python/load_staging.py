
import csv
from pathlib import Path

from db import get_connection


# ==========================================
# BRIGHTCART CSV DATA LOADER
# ==========================================

# Project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Source CSV folder
SOURCE_DIR = PROJECT_DIR / "data" / "source"


# CSV files and corresponding staging tables
FILES = {
    "customers.csv": "customers",
    "products.csv": "products",
    "stores.csv": "stores",
    "orders.csv": "orders",
    "sales_details.csv": "sales_details"
}


def load_csv_files():

    connection = None
    cursor = None

    try:

        # Connect to PostgreSQL
        connection = get_connection()
        cursor = connection.cursor()

        print("Connected to BrightCart database!")

        # Clear previous staging data
        print("\nClearing old staging records...")

        for table in FILES.values():

            cursor.execute(
                f"TRUNCATE TABLE staging.{table}"
            )

        print("Old staging records cleared.")

        # Load all CSV files
        print("\nStarting CSV loading...\n")

        for filename, table in FILES.items():

            file_path = SOURCE_DIR / filename

            if not file_path.exists():
                raise FileNotFoundError(
                    f"File not found: {file_path}"
                )

            print(f"Loading {filename}...")

            with open(
                file_path,
                "r",
                encoding="utf-8",
                newline=""
            ) as file:

                reader = csv.reader(file)

                # Read CSV column names
                columns = next(reader)

                # Build column list
                column_names = ", ".join(
                    f'"{column}"'
                    for column in columns
                )

                # IMPORTANT: HEADER TRUE skips CSV headings
                copy_sql = (
                    f"COPY staging.{table} ({column_names}) "
                    "FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
                )

                # Move file pointer to beginning
                file.seek(0)

                # Load CSV into PostgreSQL
                cursor.copy_expert(
                    copy_sql,
                    file
                )

            # Verify loaded row count
            cursor.execute(
                f"SELECT COUNT(*) FROM staging.{table}"
            )

            row_count = cursor.fetchone()[0]

            print(
                f"{table}: {row_count:,} rows loaded"
            )

        # Commit all changes
        connection.commit()

        print("\n================================")
        print("ALL FILES LOADED SUCCESSFULLY!")
        print("================================")

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nDATA LOADING FAILED!")
        print("Error:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    load_csv_files()
