"""Writers for bronze datasets."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from mercado_financeiro.config import (
    build_bcb_ptax_run_filename,
    build_bcb_sgs_run_filename,
)


def build_bcb_sgs_schema() -> pa.Schema:
    """Return the Parquet schema used by the SGS bronze dataset."""

    return pa.schema(
        [
            pa.field("source_name", pa.string(), nullable=False),
            pa.field("series_id", pa.string(), nullable=False),
            pa.field("series_name", pa.string(), nullable=False),
            pa.field("reference_date", pa.date32(), nullable=False),
            pa.field("value", pa.decimal128(20, 9), nullable=False),
            pa.field("source_url", pa.string(), nullable=False),
            pa.field("extracted_at", pa.timestamp("us", tz="UTC"), nullable=False),
            pa.field("extraction_start_date", pa.date32(), nullable=False),
            pa.field("extraction_end_date", pa.date32(), nullable=False),
        ]
    )


def write_bcb_sgs_parquet(
    records: list[dict[str, Any]],
    output_dir: Path,
    series_id: str,
    start_date: date,
    end_date: date,
    extracted_at: datetime,
) -> Path:
    """Persist a normalized SGS bronze dataset to Parquet."""

    extraction_date = extracted_at.date().isoformat()
    # Avoid hive-style directory names here because the file already contains
    # the same business columns and we are not writing a partitioned dataset.
    run_dir = output_dir / f"series_{series_id}" / f"extracted_{extraction_date}"
    run_dir.mkdir(parents=True, exist_ok=True)

    output_path = run_dir / build_bcb_sgs_run_filename(
        series_id=series_id,
        start_date=start_date,
        end_date=end_date,
    )
    table = pa.Table.from_pylist(records, schema=build_bcb_sgs_schema())
    pq.write_table(table, output_path)

    return output_path
def build_bcb_ptax_schema() -> pa.Schema:
    """Return the Parquet schema used by the PTAX bronze dataset."""

    return pa.schema(
        [
            pa.field("source_name", pa.string(), nullable=False),
            pa.field("currency_code", pa.string(), nullable=False),
            pa.field("quote_timestamp", pa.timestamp("us"), nullable=False),
            pa.field("quote_date", pa.date32(), nullable=False),
            pa.field("quote_buy", pa.decimal128(20, 9), nullable=False),
            pa.field("quote_sell", pa.decimal128(20, 9), nullable=False),
            pa.field("bulletin_type", pa.string(), nullable=False),
            pa.field("parity_buy", pa.decimal128(20, 9), nullable=False),
            pa.field("parity_sell", pa.decimal128(20, 9), nullable=False),
            pa.field("source_url", pa.string(), nullable=False),
            pa.field("extracted_at", pa.timestamp("us", tz="UTC"), nullable=False),
        ]
    )


def write_bcb_ptax_parquet(
    records: list[dict[str, Any]],
    output_dir: Path,
    currency_code: str,
    start_date: date,
    end_date: date,
    extracted_at: datetime,
) -> Path:
    """Persist a normalized PTAX bronze dataset to Parquet."""

    extraction_date = extracted_at.date().isoformat()
    run_dir = output_dir / f"currency_{currency_code}" / f"extracted_{extraction_date}"
    run_dir.mkdir(parents=True, exist_ok=True)

    output_path = run_dir / build_bcb_ptax_run_filename(
        currency_code=currency_code,
        start_date=start_date,
        end_date=end_date,
    )

    table = pa.Table.from_pylist(records, schema=build_bcb_ptax_schema())
    pq.write_table(table, output_path)

    return output_path
