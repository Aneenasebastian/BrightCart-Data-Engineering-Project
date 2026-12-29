
import argparse
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

from db import get_connection


PROJECT_DIR = Path(__file__).resolve().parent.parent
PYTHON_DIR = PROJECT_DIR / "python"
INCREMENTAL_DIR = PROJECT_DIR / "data" / "incremental"
SILVER_DIR = PROJECT_DIR / "data" / "silver"


def run_script(script_name, arguments=None):
    command = [
        sys.executable,
        str(PYTHON_DIR / script_name)
    ]

    if arguments:
        command.extend(arguments)

    print("\nRunning:", script_name)

    subprocess.run(
        command,
        cwd=PROJECT_DIR,
        check=True
    )


def create_audit_run(batch_id, run_type):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO audit.pipeline_runs (
            batch_id,
            run_type,
            started_at,
            status
        )
        VALUES (%s, %s, %s, 'RUNNING')
        RETURNING run_id
    """, (
        batch_id,
        run_type,
        datetime.now(timezone.utc)
    ))

    run_id = cursor.fetchone()[0]

    connection.commit()
    cursor.close()
    connection.close()

    return run_id


def update_audit(
    run_id,
    status,
    source_rows=0,
    silver_rows=0,
    gold_rows=0,
    error_message=None
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE audit.pipeline_runs
        SET completed_at = %s,
            status = %s,
            source_rows = %s,
            silver_rows = %s,
            gold_rows = %s,
            error_message = %s
        WHERE run_id = %s
    """, (
        datetime.now(timezone.utc),
        status,
        source_rows,
        silver_rows,
        gold_rows,
        error_message,
        run_id
    ))

    connection.commit()
    cursor.close()
    connection.close()


def get_latest_incremental_batch():
    batches = sorted(
        [
            folder for folder in INCREMENTAL_DIR.iterdir()
            if folder.is_dir()
        ]
    )

    if not batches:
        raise FileNotFoundError(
            "No incremental data batch found."
        )

    return batches[-1]


def get_silver_counts(batch_dir):
    with open(
        batch_dir / "_manifest.json",
        "r",
        encoding="utf-8"
    ) as file:
        manifest = json.load(file)

    summary = manifest.get("summary", {})

    source_rows = sum(
        item["source_rows"] for item in summary.values()
    )

    silver_rows = sum(
        item["silver_rows"] for item in summary.values()
    )

    return source_rows, silver_rows


def run_pipeline(change_date):
    print("\n" + "=" * 55)
    print("BRIGHTCART INCREMENTAL PIPELINE")
    print("=" * 55)

    run_id = None
    batch_id = "pending"

    try:
        # Step 1: Generate incremental data
        run_script(
            "generate_data.py",
            ["--incremental", "--date", change_date]
        )

        # Identify the generated batch
        incremental_batch = get_latest_incremental_batch()
        batch_id = incremental_batch.name

        # Step 2: Create audit record
        run_id = create_audit_run(
            batch_id,
            "INCREMENTAL"
        )

        # Step 3: Bronze ingestion
        run_script(
            "bronze_ingestion.py",
            [
                "--incremental",
                "--date", change_date,
                "--batch-id", batch_id
            ]
        )

        # Step 4: Bronze to Silver
        run_script("bronze_to_silver.py")

        # Identify the latest Silver batch
        silver_batches = sorted(
            [
                folder for folder in SILVER_DIR.iterdir()
                if folder.is_dir()
            ]
        )

        silver_batch = silver_batches[-1]

        source_rows, silver_rows = get_silver_counts(
            silver_batch
        )

        # Step 5: Silver to Gold
        run_script("silver_to_gold.py")

        # Record successful completion
        update_audit(
            run_id,
            "SUCCESS",
            source_rows=source_rows,
            silver_rows=silver_rows,
            gold_rows=2000
        )

        print("\n" + "=" * 55)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 55)
        print("Batch ID:", batch_id)
        print("Audit Run ID:", run_id)

    except Exception as error:
        if run_id is not None:
            update_audit(
                run_id,
                "FAILED",
                error_message=str(error)
            )

        print("\nPIPELINE FAILED")
        print("Error:", error)

        raise


if __name__ == "__main__":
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
            "Use --incremental to run this pipeline."
        )

    run_pipeline(args.date)
