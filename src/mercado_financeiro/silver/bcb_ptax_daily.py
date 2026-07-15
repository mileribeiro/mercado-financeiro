"""BCB PTAX daily silver transformation."""

from __future__ import annotations

import argparse
import logging
import unicodedata
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

import pyarrow as pa
import pyarrow.parquet as pq

from mercado_financeiro.config import SILVER_ROOT, build_bcb_ptax_daily_run_filename, utc_now
from mercado_financeiro.logging import configure_logging


LOGGER = logging.getLogger(__name__)
SOURCE_NAME = "bcb_ptax"
SILVER_DATASET_NAME = "bcb_ptax_daily"
SELECTION_RULE_FECHAMENTO = "preferred_fechamento"
SELECTION_RULE_LATEST = "latest_quote_fallback"


def normalize_bulletin_type(value: str) -> str:
    """Normalize PTAX bulletin types to a stable ASCII form."""

    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return normalized.strip().lower().replace(" ", "_")


def validate_bronze_ptax_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate the minimum schema expected from the PTAX bronze dataset."""

    validated_records: list[dict[str, Any]] = []

    for record in records:
        required_fields = {
            "currency_code",
            "quote_timestamp",
            "quote_date",
            "quote_buy",
            "quote_sell",
            "bulletin_type",
            "parity_buy",
            "parity_sell",
            "source_url",
            "extracted_at",
        }
        missing_fields = [field for field in required_fields if field not in record]
        if missing_fields:
            raise ValueError(f"Missing required bronze PTAX fields: {missing_fields}")

        validated_records.append(record)

    if not validated_records:
        raise ValueError("The PTAX bronze dataset is empty.")

    return validated_records


def select_daily_quote(rows: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    """Pick the representative daily quote using the agreed business rule."""

    fechamento_rows = [
        row for row in rows if normalize_bulletin_type(str(row["bulletin_type"])) == "fechamento"
    ]

    if fechamento_rows:
        selected_row = max(fechamento_rows, key=lambda row: row["quote_timestamp"])
        return selected_row, SELECTION_RULE_FECHAMENTO

    selected_row = max(rows, key=lambda row: row["quote_timestamp"])
    return selected_row, SELECTION_RULE_LATEST


def transform_bcb_ptax_to_daily_silver(
    bronze_records: Iterable[dict[str, Any]],
    source_file_path: str,
    transformed_at: datetime,
) -> list[dict[str, Any]]:
    """Convert PTAX intraday bronze quotes into one daily silver row per currency."""

    validated_records = validate_bronze_ptax_records(bronze_records)
    grouped_rows: dict[tuple[str, date], list[dict[str, Any]]] = defaultdict(list)

    for record in validated_records:
        key = (record["currency_code"], record["quote_date"])
        grouped_rows[key].append(record)

    silver_records: list[dict[str, Any]] = []

    for (currency_code, quote_date), rows in sorted(grouped_rows.items()):
        selected_row, selection_rule = select_daily_quote(rows)

        silver_records.append(
            {
                "source_name": SOURCE_NAME,
                "currency_code": currency_code,
                "quote_date": quote_date,
                "quote_timestamp": selected_row["quote_timestamp"],
                "quote_buy": selected_row["quote_buy"],
                "quote_sell": selected_row["quote_sell"],
                "bulletin_type": normalize_bulletin_type(str(selected_row["bulletin_type"])),
                "parity_buy": selected_row["parity_buy"],
                "parity_sell": selected_row["parity_sell"],
                "selection_rule": selection_rule,
                "source_file_path": source_file_path,
                "transformed_at": transformed_at,
            }
        )

    return silver_records


def build_bcb_ptax_daily_schema() -> pa.Schema:
    """Return the Parquet schema used by the PTAX silver daily dataset."""

    return pa.schema(
        [
            pa.field("source_name", pa.string(), nullable=False),
            pa.field("currency_code", pa.string(), nullable=False),
            pa.field("quote_date", pa.date32(), nullable=False),
            pa.field("quote_timestamp", pa.timestamp("us"), nullable=False),
            pa.field("quote_buy", pa.decimal128(20, 9), nullable=False),
            pa.field("quote_sell", pa.decimal128(20, 9), nullable=False),
            pa.field("bulletin_type", pa.string(), nullable=False),
            pa.field("parity_buy", pa.decimal128(20, 9), nullable=False),
            pa.field("parity_sell", pa.decimal128(20, 9), nullable=False),
            pa.field("selection_rule", pa.string(), nullable=False),
            pa.field("source_file_path", pa.string(), nullable=False),
            pa.field("transformed_at", pa.timestamp("us", tz="UTC"), nullable=False),
        ]
    )


def write_bcb_ptax_daily_silver(
    records: list[dict[str, Any]],
    output_root: Path,
    currency_code: str,
    transformed_at: datetime,
) -> Path:
    """Persist the PTAX silver daily dataset to Parquet."""

    transform_date = transformed_at.date().isoformat()
    output_dir = output_root / SILVER_DATASET_NAME / f"currency_{currency_code}" / f"transformed_{transform_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / build_bcb_ptax_daily_run_filename(currency_code)
    table = pa.Table.from_pylist(records, schema=build_bcb_ptax_daily_schema())
    pq.write_table(table, output_path)

    return output_path


def run_bcb_ptax_daily_silver(
    bronze_path: Path,
    output_root: Path = SILVER_ROOT,
) -> dict[str, Any]:
    """Run the PTAX bronze-to-silver daily transformation."""

    LOGGER.info("Starting PTAX silver transformation from %s", bronze_path)
    table = pq.read_table(bronze_path)
    bronze_records = table.to_pylist()
    transformed_at = utc_now()

    silver_records = transform_bcb_ptax_to_daily_silver(
        bronze_records=bronze_records,
        source_file_path=str(bronze_path),
        transformed_at=transformed_at,
    )

    currency_codes = sorted({record["currency_code"] for record in silver_records})
    if len(currency_codes) != 1:
        raise ValueError(
            "This first silver implementation expects a single currency per bronze file."
        )

    output_path = write_bcb_ptax_daily_silver(
        records=silver_records,
        output_root=output_root,
        currency_code=currency_codes[0],
        transformed_at=transformed_at,
    )

    LOGGER.info("Finished PTAX silver transformation with %s rows.", len(silver_records))

    return {
        "source_name": SOURCE_NAME,
        "currency_code": currency_codes[0],
        "row_count": len(silver_records),
        "output_path": str(output_path),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the command-line interface for the PTAX silver transformation."""

    parser = argparse.ArgumentParser(description="Run the BCB PTAX daily silver transformation.")
    parser.add_argument(
        "--bronze-path",
        required=True,
        help="Path to the PTAX bronze Parquet file.",
    )
    return parser


def main() -> int:
    """Command-line entry point for the PTAX silver transformation."""

    configure_logging()
    parser = build_argument_parser()
    args = parser.parse_args()

    bronze_path = Path(args.bronze_path)
    if not bronze_path.exists():
        parser.error(f"--bronze-path does not exist: {bronze_path}")

    result = run_bcb_ptax_daily_silver(bronze_path=bronze_path)
    LOGGER.info("Silver output file: %s", result["output_path"])
    LOGGER.info("Silver row count: %s", result["row_count"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

