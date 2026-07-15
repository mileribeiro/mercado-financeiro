"""BCB SGS bronze ingestion pipeline."""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable
from urllib.parse import urlencode
from urllib.request import urlopen

from mercado_financeiro.config import (
    DEFAULT_BCB_SGS_SERIES,
    BcbSgsIngestionConfig,
    BcbSgsSeriesConfig,
    utc_now,
)
from mercado_financeiro.logging import configure_logging
from mercado_financeiro.storage.bronze_writer import write_bcb_sgs_parquet


LOGGER = logging.getLogger(__name__)
SOURCE_NAME = "bcb_sgs"
BCB_SGS_URL_TEMPLATE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{series_id}/dados"


def parse_iso_date(value: str) -> date:
    """Parse an ISO date passed from the command line."""

    return datetime.strptime(value, "%Y-%m-%d").date()


def to_bcb_date(value: date) -> str:
    """Convert an internal date to the BCB request format."""

    return value.strftime("%d/%m/%Y")


def build_bcb_sgs_url(series_id: str, start_date: date, end_date: date) -> str:
    """Build the BCB SGS endpoint URL with request parameters."""

    base_url = BCB_SGS_URL_TEMPLATE.format(series_id=series_id)
    query = urlencode(
        {
            "formato": "json",
            "dataInicial": to_bcb_date(start_date),
            "dataFinal": to_bcb_date(end_date),
        }
    )
    return f"{base_url}?{query}"


def fetch_bcb_sgs_series(source_url: str) -> list[dict[str, Any]]:
    """Fetch one SGS series payload from the public BCB API."""

    with urlopen(source_url, timeout=30) as response:
        payload = response.read().decode("utf-8")

    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError("Unexpected BCB SGS response format.")

    return data


def transform_bcb_sgs_payload(
    payload: Iterable[dict[str, Any]],
    series: BcbSgsSeriesConfig,
    source_url: str,
    extracted_at: datetime,
    start_date: date,
    end_date: date,
) -> list[dict[str, Any]]:
    """Normalize the raw SGS payload into the bronze contract."""

    records: list[dict[str, Any]] = []

    for row in payload:
        try:
            reference_date = datetime.strptime(row["data"], "%d/%m/%Y").date()
            value = Decimal(str(row["valor"]))
        except (KeyError, ValueError, InvalidOperation) as exc:
            raise ValueError(f"Invalid SGS row: {row}") from exc

        records.append(
            {
                "source_name": SOURCE_NAME,
                "series_id": series.series_id,
                "series_name": series.series_name,
                "reference_date": reference_date,
                "value": value,
                "source_url": source_url,
                "extracted_at": extracted_at,
                "extraction_start_date": start_date,
                "extraction_end_date": end_date,
            }
        )

    return records


def validate_bcb_sgs_records(records: list[dict[str, Any]]) -> None:
    """Validate the minimum quality rules for the bronze contract."""

    if not records:
        raise ValueError("The SGS extraction returned no rows.")

    seen_keys: set[tuple[str, date]] = set()

    for record in records:
        series_id = record["series_id"]
        reference_date = record["reference_date"]
        value = record["value"]

        if not series_id:
            raise ValueError("series_id cannot be null or empty.")
        if not isinstance(reference_date, date):
            raise ValueError("reference_date must be a date.")
        if not isinstance(value, Decimal):
            raise ValueError("value must be a Decimal.")

        key = (series_id, reference_date)
        if key in seen_keys:
            raise ValueError(
                f"Duplicate SGS key detected for series_id={series_id} and reference_date={reference_date}."
            )
        seen_keys.add(key)


def run_bcb_sgs_ingestion(config: BcbSgsIngestionConfig) -> dict[str, Any]:
    """Run the end-to-end bronze ingestion for one SGS series."""

    source_url = build_bcb_sgs_url(
        series_id=config.series.series_id,
        start_date=config.start_date,
        end_date=config.end_date,
    )
    extracted_at = utc_now()

    LOGGER.info(
        "Starting BCB SGS extraction for series_id=%s between %s and %s",
        config.series.series_id,
        config.start_date.isoformat(),
        config.end_date.isoformat(),
    )

    raw_payload = fetch_bcb_sgs_series(source_url)
    records = transform_bcb_sgs_payload(
        payload=raw_payload,
        series=config.series,
        source_url=source_url,
        extracted_at=extracted_at,
        start_date=config.start_date,
        end_date=config.end_date,
    )
    validate_bcb_sgs_records(records)

    output_path = write_bcb_sgs_parquet(
        records=records,
        output_dir=config.output_dir,
        series_id=config.series.series_id,
        start_date=config.start_date,
        end_date=config.end_date,
        extracted_at=extracted_at,
    )

    LOGGER.info("Finished BCB SGS extraction with %s rows.", len(records))

    return {
        "source_name": SOURCE_NAME,
        "series_id": config.series.series_id,
        "series_name": config.series.series_name,
        "row_count": len(records),
        "output_path": str(output_path),
        "start_date": config.start_date.isoformat(),
        "end_date": config.end_date.isoformat(),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the command-line interface for the SGS ingestion."""

    parser = argparse.ArgumentParser(description="Run the BCB SGS bronze ingestion.")
    parser.add_argument(
        "--start-date",
        required=True,
        help="Extraction start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--end-date",
        required=True,
        help="Extraction end date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--series-id",
        default=DEFAULT_BCB_SGS_SERIES.series_id,
        help="SGS series identifier. Defaults to 432.",
    )
    parser.add_argument(
        "--series-name",
        default=DEFAULT_BCB_SGS_SERIES.series_name,
        help="Logical series name stored in the bronze dataset.",
    )
    return parser


def main() -> int:
    """Command-line entry point for the pipeline."""

    configure_logging()
    parser = build_argument_parser()
    args = parser.parse_args()

    start_date = parse_iso_date(args.start_date)
    end_date = parse_iso_date(args.end_date)

    if end_date < start_date:
        parser.error("--end-date must be greater than or equal to --start-date.")

    config = BcbSgsIngestionConfig(
        series=BcbSgsSeriesConfig(series_id=args.series_id, series_name=args.series_name),
        start_date=start_date,
        end_date=end_date,
    )
    result = run_bcb_sgs_ingestion(config)
    LOGGER.info("Ingestion result: %s", asdict(config.series))
    LOGGER.info("Output file: %s", result["output_path"])
    LOGGER.info("Extracted rows: %s", result["row_count"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

