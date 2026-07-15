"""BCB SGS daily silver transformation."""

from __future__ import annotations

import argparse
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

import pyarrow as pa
import pyarrow.parquet as pq

from mercado_financeiro.config import SILVER_ROOT, build_bcb_sgs_daily_run_filename, utc_now
from mercado_financeiro.logging import configure_logging


LOGGER = logging.getLogger(__name__)
SOURCE_NAME = "bcb_sgs"
SILVER_DATASET_NAME = "bcb_sgs_daily"


def validate_bronze_sgs_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate the minimum schema expected from the SGS bronze dataset."""

    validated_records: list[dict[str, Any]] = []

    for record in records:
        required_fields = {
            "series_id",
            "series_name",
            "reference_date",
            "value",
            "source_url",
            "extracted_at",
        }
        missing_fields = [field for field in required_fields if field not in record]
        if missing_fields:
            raise ValueError(f"Missing required bronze SGS fields: {missing_fields}")

        validated_records.append(record)

    if not validated_records:
        raise ValueError("The SGS bronze dataset is empty.")

    return validated_records


def transform_bcb_sgs_to_daily_silver(
    bronze_records: Iterable[dict[str, Any]],
    source_file_path: str,
    transformed_at: datetime,
) -> list[dict[str, Any]]:
    """Convert SGS bronze rows into the silver daily contract."""

    validated_records = validate_bronze_sgs_records(bronze_records)
    seen_keys: set[tuple[str, date]] = set()
    silver_records: list[dict[str, Any]] = []

    for record in sorted(validated_records, key=lambda row: (row["series_id"], row["reference_date"])):
        key = (record["series_id"], record["reference_date"])
        if key in seen_keys:
            raise ValueError(
                "Duplicate SGS key detected in bronze dataset for "
                f"series_id={record['series_id']} and reference_date={record['reference_date']}."
            )
        seen_keys.add(key)

        silver_records.append(
            {
                "source_name": SOURCE_NAME,
                "series_id": record["series_id"],
                "series_name": str(record["series_name"]).strip().lower(),
                "reference_date": record["reference_date"],
                "value": record["value"],
                "source_file_path": source_file_path,
                "transformed_at": transformed_at,
            }
        )

    return silver_records


def build_bcb_sgs_daily_schema() -> pa.Schema:
    """Return the Parquet schema used by the SGS silver daily dataset."""

    return pa.schema(
        [
            pa.field("source_name", pa.string(), nullable=False),
            pa.field("series_id", pa.string(), nullable=False),
            pa.field("series_name", pa.string(), nullable=False),
            pa.field("reference_date", pa.date32(), nullable=False),
            pa.field("value", pa.decimal128(20, 9), nullable=False),
            pa.field("source_file_path", pa.string(), nullable=False),
            pa.field("transformed_at", pa.timestamp("us", tz="UTC"), nullable=False),
        ]
    )


def write_bcb_sgs_daily_silver(
    records: list[dict[str, Any]],
    output_root: Path,
    series_id: str,
    transformed_at: datetime,
) -> Path:
    """Persist the SGS silver daily dataset to Parquet."""

    transform_date = transformed_at.date().isoformat()
    output_dir = output_root / SILVER_DATASET_NAME / f"series_{series_id}" / f"transformed_{transform_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / build_bcb_sgs_daily_run_filename(series_id)
    table = pa.Table.from_pylist(records, schema=build_bcb_sgs_daily_schema())
    pq.write_table(table, output_path)

    return output_path


def run_bcb_sgs_daily_silver(
    bronze_path: Path,
    output_root: Path = SILVER_ROOT,
) -> dict[str, Any]:
    """Run the SGS bronze-to-silver daily transformation."""

    LOGGER.info("Starting SGS silver transformation from %s", bronze_path)
    table = pq.read_table(bronze_path)
    bronze_records = table.to_pylist()
    transformed_at = utc_now()

    silver_records = transform_bcb_sgs_to_daily_silver(
        bronze_records=bronze_records,
        source_file_path=str(bronze_path),
        transformed_at=transformed_at,
    )

    series_ids = sorted({record["series_id"] for record in silver_records})
    if len(series_ids) != 1:
        raise ValueError(
            "This first silver implementation expects a single series per bronze file."
        )

    output_path = write_bcb_sgs_daily_silver(
        records=silver_records,
        output_root=output_root,
        series_id=series_ids[0],
        transformed_at=transformed_at,
    )

    LOGGER.info("Finished SGS silver transformation with %s rows.", len(silver_records))

    return {
        "source_name": SOURCE_NAME,
        "series_id": series_ids[0],
        "row_count": len(silver_records),
        "output_path": str(output_path),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the command-line interface for the SGS silver transformation."""

    parser = argparse.ArgumentParser(description="Run the BCB SGS daily silver transformation.")
    parser.add_argument(
        "--bronze-path",
        required=True,
        help="Path to the SGS bronze Parquet file.",
    )
    return parser


def main() -> int:
    """Command-line entry point for the SGS silver transformation."""

    configure_logging()
    parser = build_argument_parser()
    args = parser.parse_args()

    bronze_path = Path(args.bronze_path)
    if not bronze_path.exists():
        parser.error(f"--bronze-path does not exist: {bronze_path}")

    result = run_bcb_sgs_daily_silver(bronze_path=bronze_path)
    LOGGER.info("Silver output file: %s", result["output_path"])
    LOGGER.info("Silver row count: %s", result["row_count"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
