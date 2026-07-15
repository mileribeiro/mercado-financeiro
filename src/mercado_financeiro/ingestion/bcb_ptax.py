"""BCB PTAX bronze ingestion pipeline."""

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
    DEFAULT_BCB_PTAX_CURRENCY,
    BcbPtaxCurrencyConfig,
    BcbPtaxIngestionConfig,
    utc_now,
)
from mercado_financeiro.logging import configure_logging
from mercado_financeiro.storage.bronze_writer import write_bcb_ptax_parquet


LOGGER = logging.getLogger(__name__)
SOURCE_NAME = "bcb_ptax"
PTAX_BASE_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
    "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
)


def parse_iso_date(value: str) -> date:
    """Parse an ISO date passed from the command line."""

    return datetime.strptime(value, "%Y-%m-%d").date()


def to_ptax_date(value: date) -> str:
    """Convert an internal date to the PTAX request format."""

    return value.strftime("%m-%d-%Y")


def build_bcb_ptax_url(currency_code: str, start_date: date, end_date: date) -> str:
    """Build the PTAX endpoint URL with request parameters."""

    query = urlencode(
        {
            "@moeda": f"'{currency_code}'",
            "@dataInicial": f"'{to_ptax_date(start_date)}'",
            "@dataFinalCotacao": f"'{to_ptax_date(end_date)}'",
            "$format": "json",
        }
    )
    return f"{PTAX_BASE_URL}?{query}"


def parse_ptax_timestamp(value: str) -> datetime:
    """Parse PTAX timestamps with or without fractional seconds."""

    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    raise ValueError(f"Invalid PTAX timestamp: {value}")


def fetch_bcb_ptax_quotes(source_url: str) -> list[dict[str, Any]]:
    """Fetch one PTAX payload from the public BCB API."""

    with urlopen(source_url, timeout=30) as response:
        payload = response.read().decode("utf-8")

    data = json.loads(payload)
    if not isinstance(data, dict) or not isinstance(data.get("value"), list):
        raise ValueError("Unexpected BCB PTAX response format.")

    return data["value"]


def transform_bcb_ptax_payload(
    payload: Iterable[dict[str, Any]],
    currency: BcbPtaxCurrencyConfig,
    source_url: str,
    extracted_at: datetime,
) -> list[dict[str, Any]]:
    """Normalize the raw PTAX payload into the bronze contract."""

    records: list[dict[str, Any]] = []

    for row in payload:
        try:
            quote_timestamp = parse_ptax_timestamp(row["dataHoraCotacao"])
            quote_buy = Decimal(str(row["cotacaoCompra"]))
            quote_sell = Decimal(str(row["cotacaoVenda"]))
            parity_buy = Decimal(str(row["paridadeCompra"]))
            parity_sell = Decimal(str(row["paridadeVenda"]))
            bulletin_type = str(row["tipoBoletim"])
        except (KeyError, ValueError, InvalidOperation) as exc:
            raise ValueError(f"Invalid PTAX row: {row}") from exc

        records.append(
            {
                "source_name": SOURCE_NAME,
                "currency_code": currency.currency_code,
                "quote_timestamp": quote_timestamp,
                "quote_date": quote_timestamp.date(),
                "quote_buy": quote_buy,
                "quote_sell": quote_sell,
                "bulletin_type": bulletin_type,
                "parity_buy": parity_buy,
                "parity_sell": parity_sell,
                "source_url": source_url,
                "extracted_at": extracted_at,
            }
        )

    return records


def validate_bcb_ptax_records(records: list[dict[str, Any]]) -> None:
    """Validate the minimum quality rules for the bronze contract."""

    if not records:
        raise ValueError("The PTAX extraction returned no rows.")

    seen_keys: set[tuple[str, datetime, str]] = set()

    for record in records:
        currency_code = record["currency_code"]
        quote_timestamp = record["quote_timestamp"]
        bulletin_type = record["bulletin_type"]
        quote_buy = record["quote_buy"]
        quote_sell = record["quote_sell"]

        if not currency_code:
            raise ValueError("currency_code cannot be null or empty.")
        if not isinstance(quote_timestamp, datetime):
            raise ValueError("quote_timestamp must be a datetime.")
        if not bulletin_type:
            raise ValueError("bulletin_type cannot be null or empty.")
        if not isinstance(quote_buy, Decimal) or not isinstance(quote_sell, Decimal):
            raise ValueError("quote_buy and quote_sell must be Decimal values.")

        key = (currency_code, quote_timestamp, bulletin_type)
        if key in seen_keys:
            raise ValueError(
                "Duplicate PTAX key detected for "
                f"currency_code={currency_code}, quote_timestamp={quote_timestamp} "
                f"and bulletin_type={bulletin_type}."
            )
        seen_keys.add(key)


def run_bcb_ptax_ingestion(config: BcbPtaxIngestionConfig) -> dict[str, Any]:
    """Run the end-to-end bronze ingestion for one PTAX currency."""

    source_url = build_bcb_ptax_url(
        currency_code=config.currency.currency_code,
        start_date=config.start_date,
        end_date=config.end_date,
    )
    extracted_at = utc_now()

    LOGGER.info(
        "Starting BCB PTAX extraction for currency=%s between %s and %s",
        config.currency.currency_code,
        config.start_date.isoformat(),
        config.end_date.isoformat(),
    )

    raw_payload = fetch_bcb_ptax_quotes(source_url)
    records = transform_bcb_ptax_payload(
        payload=raw_payload,
        currency=config.currency,
        source_url=source_url,
        extracted_at=extracted_at,
    )
    validate_bcb_ptax_records(records)

    output_path = write_bcb_ptax_parquet(
        records=records,
        output_dir=config.output_dir,
        currency_code=config.currency.currency_code,
        start_date=config.start_date,
        end_date=config.end_date,
        extracted_at=extracted_at,
    )

    LOGGER.info("Finished BCB PTAX extraction with %s rows.", len(records))

    return {
        "source_name": SOURCE_NAME,
        "currency_code": config.currency.currency_code,
        "row_count": len(records),
        "output_path": str(output_path),
        "start_date": config.start_date.isoformat(),
        "end_date": config.end_date.isoformat(),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the command-line interface for the PTAX ingestion."""

    parser = argparse.ArgumentParser(description="Run the BCB PTAX bronze ingestion.")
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
        "--currency-code",
        default=DEFAULT_BCB_PTAX_CURRENCY.currency_code,
        help="PTAX currency code. Defaults to USD.",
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

    config = BcbPtaxIngestionConfig(
        currency=BcbPtaxCurrencyConfig(currency_code=args.currency_code),
        start_date=start_date,
        end_date=end_date,
    )
    result = run_bcb_ptax_ingestion(config)
    LOGGER.info("Ingestion result: %s", asdict(config.currency))
    LOGGER.info("Output file: %s", result["output_path"])
    LOGGER.info("Extracted rows: %s", result["row_count"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
