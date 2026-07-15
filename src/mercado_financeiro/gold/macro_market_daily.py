"""Gold dataset joining PTAX daily with Selic daily."""

from __future__ import annotations

import argparse
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

import pyarrow as pa
import pyarrow.parquet as pq

from mercado_financeiro.config import GOLD_ROOT, build_macro_market_daily_run_filename, utc_now
from mercado_financeiro.logging import configure_logging


LOGGER = logging.getLogger(__name__)
DATASET_NAME = "macro_market_daily"


def validate_ptax_silver_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate the minimum schema expected from the PTAX silver dataset."""

    validated_records: list[dict[str, Any]] = []

    for record in records:
        required_fields = {
            "currency_code",
            "quote_date",
            "quote_buy",
            "quote_sell",
            "source_file_path",
        }
        missing_fields = [field for field in required_fields if field not in record]
        if missing_fields:
            raise ValueError(f"Missing required PTAX silver fields: {missing_fields}")
        validated_records.append(record)

    if not validated_records:
        raise ValueError("The PTAX silver dataset is empty.")

    return validated_records


def validate_sgs_silver_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate the minimum schema expected from the SGS silver dataset."""

    validated_records: list[dict[str, Any]] = []

    for record in records:
        required_fields = {
            "series_id",
            "series_name",
            "reference_date",
            "value",
            "source_file_path",
        }
        missing_fields = [field for field in required_fields if field not in record]
        if missing_fields:
            raise ValueError(f"Missing required SGS silver fields: {missing_fields}")
        validated_records.append(record)

    if not validated_records:
        raise ValueError("The SGS silver dataset is empty.")

    return validated_records


def build_macro_market_daily_records(
    ptax_records: Iterable[dict[str, Any]],
    sgs_records: Iterable[dict[str, Any]],
    transformed_at: datetime,
) -> list[dict[str, Any]]:
    """Build the first gold dataset using PTAX as the driving table."""

    validated_ptax_records = validate_ptax_silver_records(ptax_records)
    validated_sgs_records = validate_sgs_silver_records(sgs_records)

    currency_codes = sorted({record["currency_code"] for record in validated_ptax_records})
    if len(currency_codes) != 1:
        raise ValueError("This first gold implementation expects a single PTAX currency.")

    series_ids = sorted({record["series_id"] for record in validated_sgs_records})
    if len(series_ids) != 1:
        raise ValueError("This first gold implementation expects a single SGS series.")

    series_names = sorted({record["series_name"] for record in validated_sgs_records})
    if len(series_names) != 1:
        raise ValueError("This first gold implementation expects a single SGS series name.")

    sgs_by_date = {record["reference_date"]: record for record in validated_sgs_records}

    gold_records: list[dict[str, Any]] = []

    for ptax_record in sorted(validated_ptax_records, key=lambda row: row["quote_date"]):
        sgs_record = sgs_by_date.get(ptax_record["quote_date"])

        gold_records.append(
            {
                "reference_date": ptax_record["quote_date"],
                "ptax_currency_code": currency_codes[0],
                "ptax_usd_buy": ptax_record["quote_buy"],
                "ptax_usd_sell": ptax_record["quote_sell"],
                "selic_series_id": series_ids[0],
                "selic_series_name": series_names[0],
                "selic": sgs_record["value"] if sgs_record else None,
                "has_ptax": True,
                "has_selic": sgs_record is not None,
                "ptax_source_file_path": ptax_record["source_file_path"],
                "sgs_source_file_path": sgs_record["source_file_path"] if sgs_record else None,
                "transformed_at": transformed_at,
            }
        )

    return gold_records


def build_macro_market_daily_schema() -> pa.Schema:
    """Return the Parquet schema used by the first gold dataset."""

    return pa.schema(
        [
            pa.field("reference_date", pa.date32(), nullable=False),
            pa.field("ptax_currency_code", pa.string(), nullable=False),
            pa.field("ptax_usd_buy", pa.decimal128(20, 9), nullable=False),
            pa.field("ptax_usd_sell", pa.decimal128(20, 9), nullable=False),
            pa.field("selic_series_id", pa.string(), nullable=False),
            pa.field("selic_series_name", pa.string(), nullable=False),
            pa.field("selic", pa.decimal128(20, 9), nullable=True),
            pa.field("has_ptax", pa.bool_(), nullable=False),
            pa.field("has_selic", pa.bool_(), nullable=False),
            pa.field("ptax_source_file_path", pa.string(), nullable=False),
            pa.field("sgs_source_file_path", pa.string(), nullable=True),
            pa.field("transformed_at", pa.timestamp("us", tz="UTC"), nullable=False),
        ]
    )


def write_macro_market_daily_gold(
    records: list[dict[str, Any]],
    output_root: Path,
    currency_code: str,
    series_id: str,
    transformed_at: datetime,
) -> Path:
    """Persist the first gold dataset to Parquet."""

    transform_date = transformed_at.date().isoformat()
    output_dir = (
        output_root
        / DATASET_NAME
        / f"currency_{currency_code}"
        / f"series_{series_id}"
        / f"transformed_{transform_date}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / build_macro_market_daily_run_filename(currency_code, series_id)
    table = pa.Table.from_pylist(records, schema=build_macro_market_daily_schema())
    pq.write_table(table, output_path)

    return output_path


def run_macro_market_daily_gold(
    ptax_silver_path: Path,
    sgs_silver_path: Path,
    output_root: Path = GOLD_ROOT,
) -> dict[str, Any]:
    """Run the first gold transformation joining PTAX daily with Selic."""

    LOGGER.info(
        "Starting macro_market_daily gold transformation from ptax=%s and sgs=%s",
        ptax_silver_path,
        sgs_silver_path,
    )

    ptax_records = pq.read_table(ptax_silver_path).to_pylist()
    sgs_records = pq.read_table(sgs_silver_path).to_pylist()
    transformed_at = utc_now()

    gold_records = build_macro_market_daily_records(
        ptax_records=ptax_records,
        sgs_records=sgs_records,
        transformed_at=transformed_at,
    )

    currency_code = gold_records[0]["ptax_currency_code"]
    series_id = gold_records[0]["selic_series_id"]

    output_path = write_macro_market_daily_gold(
        records=gold_records,
        output_root=output_root,
        currency_code=currency_code,
        series_id=series_id,
        transformed_at=transformed_at,
    )

    LOGGER.info("Finished macro_market_daily gold transformation with %s rows.", len(gold_records))

    return {
        "dataset_name": DATASET_NAME,
        "currency_code": currency_code,
        "series_id": series_id,
        "row_count": len(gold_records),
        "output_path": str(output_path),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the command-line interface for the first gold transformation."""

    parser = argparse.ArgumentParser(description="Run the macro_market_daily gold transformation.")
    parser.add_argument(
        "--ptax-silver-path",
        required=True,
        help="Path to the PTAX silver daily Parquet file.",
    )
    parser.add_argument(
        "--sgs-silver-path",
        required=True,
        help="Path to the SGS silver daily Parquet file.",
    )
    return parser


def main() -> int:
    """Command-line entry point for the first gold transformation."""

    configure_logging()
    parser = build_argument_parser()
    args = parser.parse_args()

    ptax_silver_path = Path(args.ptax_silver_path)
    sgs_silver_path = Path(args.sgs_silver_path)

    if not ptax_silver_path.exists():
        parser.error(f"--ptax-silver-path does not exist: {ptax_silver_path}")
    if not sgs_silver_path.exists():
        parser.error(f"--sgs-silver-path does not exist: {sgs_silver_path}")

    result = run_macro_market_daily_gold(
        ptax_silver_path=ptax_silver_path,
        sgs_silver_path=sgs_silver_path,
    )
    LOGGER.info("Gold output file: %s", result["output_path"])
    LOGGER.info("Gold row count: %s", result["row_count"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

