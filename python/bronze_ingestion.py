
import argparse
import json
import shutil
import uuid
from pathlib import Path
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_DIR / "data" / "source"
INCREMENTAL_DIR = PROJECT_DIR / "data" / "incremental"
BRONZE_DIR = PROJECT_DIR / "data" / "bronze"


def count_rows(file_path):
    with open(file_path, "r", encoding="utf-8-sig") as file:
        return max(sum(1 for _ in file) - 1, 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--incremental", action="store_true")
    parser.add_argument("--date")
    parser.add_argument("--batch-id")
    args = parser.parse_args()

    if args.incremental:
        # Select the latest incremental batch
        if args.batch_id:
            source_batch = INCREMENTAL_DIR / args.batch_id
        else:
            batches = sorted(
                [p for p in INCREMENTAL_DIR.iterdir() if p.is_dir()]
            )
            if not batches:
                raise FileNotFoundError(
                    "No incremental batch found."
                )
            source_batch = batches[-1]

        if not source_batch.exists():
            raise FileNotFoundError(
                f"Incremental batch not found: {source_batch}"
            )

        with open(source_batch / "_manifest.json", "r") as file:
            source_manifest = json.load(file)

        if args.date and source_manifest.get("change_date") != args.date:
            raise ValueError(
                "The incremental batch date does not match the requested date."
            )

        mode = "incremental"
        change_date = source_manifest.get("change_date")

        csv_files = list(source_batch.glob("*.csv"))

    else:
        source_batch = SOURCE_DIR
        mode = "full"
        change_date = None
        csv_files = list(SOURCE_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError("No CSV files found for ingestion.")

    # Create a unique Bronze batch
    batch_id = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid.uuid4().hex[:6]
    )

    bronze_batch = BRONZE_DIR / batch_id
    bronze_batch.mkdir(parents=True, exist_ok=False)

    file_metadata = {}

    for source_file in csv_files:
        destination = bronze_batch / source_file.name

        # Copy the source file without changing its contents
        shutil.copy2(source_file, destination)

        file_metadata[source_file.stem] = {
            "file_name": source_file.name,
            "row_count": count_rows(destination),
            "size_bytes": destination.stat().st_size
        }

        print(
            f"Copied {source_file.name}: "
            f"{file_metadata[source_file.stem]['row_count']} rows"
        )

    manifest = {
        "batch_id": batch_id,
        "mode": mode,
        "change_date": change_date,
        "source_batch": source_batch.name
        if args.incremental else "source",
        "ingested_at": datetime.now().isoformat(),
        "files": file_metadata,
        "total_rows": sum(
            item["row_count"] for item in file_metadata.values()
        )
    }

    with open(bronze_batch / "_manifest.json", "w") as file:
        json.dump(manifest, file, indent=4)

    print("\nBRONZE INGESTION COMPLETED")
    print("--------------------------")
    print("Mode:", mode)
    print("Bronze batch ID:", batch_id)
    print("Files copied:", len(csv_files))
    print("Total rows:", manifest["total_rows"])
    print("Bronze folder:", bronze_batch)


if __name__ == "__main__":
    main()
