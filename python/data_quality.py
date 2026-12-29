
import json
from pathlib import Path


# ==========================================
# BRIGHTCART DATA QUALITY VERIFICATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

BRONZE_DIR = PROJECT_DIR / "data" / "bronze"
SILVER_DIR = PROJECT_DIR / "data" / "silver"


def check_data_quality():

    print("\nBRIGHTCART DATA QUALITY REPORT")
    print("=" * 50)

    # Find Silver batch folders
    batches = sorted(
        [p for p in SILVER_DIR.iterdir() if p.is_dir()]
    )

    if not batches:
        raise FileNotFoundError(
            "No Silver batch found."
        )

    batch_dir = batches[-1]
    batch_id = batch_dir.name

    bronze_manifest_path = (
        BRONZE_DIR / batch_id / "_manifest.json"
    )

    silver_manifest_path = (
        batch_dir / "_manifest.json"
    )

    # Read Bronze manifest
    with open(
        bronze_manifest_path,
        "r",
        encoding="utf-8"
    ) as file:
        bronze_manifest = json.load(file)

    # Read Silver manifest
    with open(
        silver_manifest_path,
        "r",
        encoding="utf-8"
    ) as file:
        silver_manifest = json.load(file)

    bronze_files = bronze_manifest["files"]
    silver_summary = silver_manifest["summary"]

    all_passed = True

    print("Batch ID:", batch_id)
    print("\nChecking all source files...\n")

    for filename, silver_result in silver_summary.items():

        # Original Bronze row count
        bronze_result = next(
            (
                item for item in bronze_files
                if item["source_file"] == filename
            ),
            None
        )

        if bronze_result is None:
            print("Missing Bronze manifest entry:", filename)
            all_passed = False
            continue

        source_rows = bronze_result["row_count"]

        silver_rows = silver_result["silver_rows"]

        quarantine_rows = (
            silver_result["quarantined_rows"]
        )

        duplicate_rows = (
            silver_result["removed_duplicates"]
        )

        # Calculate accounted rows
        total_accounted = (
            silver_rows
            + quarantine_rows
            + duplicate_rows
        )

        # Compare with source rows
        passed = (
            source_rows == total_accounted
            and source_rows == silver_result["source_rows"]
            and silver_result["reconciled"] is True
        )

        if not passed:
            all_passed = False

        print("------------------------------------------")
        print("File:", filename)
        print(f"Bronze source rows: {source_rows:,}")
        print(f"Silver rows: {silver_rows:,}")
        print(f"Quarantined rows: {quarantine_rows:,}")
        print(f"Removed duplicates: {duplicate_rows:,}")
        print(f"Total accounted: {total_accounted:,}")

        print(
            "Status:",
            "PASS" if passed else "FAIL"
        )

    print("\n" + "=" * 50)

    if all_passed:

        print("FINAL RESULT: ALL DATA QUALITY CHECKS PASSED")

    else:

        print("FINAL RESULT: DATA QUALITY CHECK FAILED")

    print("=" * 50)

    if not all_passed:
        raise RuntimeError(
            "Data quality verification failed."
        )


if __name__ == "__main__":

    check_data_quality()
