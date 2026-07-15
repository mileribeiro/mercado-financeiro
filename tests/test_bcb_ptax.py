"""Tests for the BCB PTAX bronze ingestion."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from mercado_financeiro.config import BcbPtaxCurrencyConfig
from mercado_financeiro.ingestion.bcb_ptax import (
    SOURCE_NAME,
    build_bcb_ptax_url,
    parse_ptax_timestamp,
    transform_bcb_ptax_payload,
    validate_bcb_ptax_records,
)
from mercado_financeiro.storage.bronze_writer import write_bcb_ptax_parquet


class BcbPtaxIngestionTests(unittest.TestCase):
    """Exercise transformation, validation and writing logic."""

    def setUp(self) -> None:
        self.currency = BcbPtaxCurrencyConfig(currency_code="USD")
        self.start_date = date(2026, 7, 1)
        self.end_date = date(2026, 7, 3)
        self.extracted_at = datetime(2026, 7, 14, 12, 0, 0, tzinfo=timezone.utc)
        self.source_url = build_bcb_ptax_url(
            currency_code=self.currency.currency_code,
            start_date=self.start_date,
            end_date=self.end_date,
        )

    def test_transform_bcb_ptax_payload_maps_contract_fields(self) -> None:
        payload = [
            {
                "paridadeCompra": 1.0,
                "paridadeVenda": 1.0,
                "cotacaoCompra": 5.1923,
                "cotacaoVenda": 5.1929,
                "dataHoraCotacao": "2026-07-01 10:11:12.055164",
                "tipoBoletim": "Abertura",
            }
        ]

        records = transform_bcb_ptax_payload(
            payload=payload,
            currency=self.currency,
            source_url=self.source_url,
            extracted_at=self.extracted_at,
        )

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source_name"], SOURCE_NAME)
        self.assertEqual(records[0]["currency_code"], "USD")
        self.assertEqual(
            records[0]["quote_timestamp"], datetime(2026, 7, 1, 10, 11, 12, 55164)
        )
        self.assertEqual(records[0]["quote_date"], date(2026, 7, 1))
        self.assertEqual(records[0]["quote_buy"], Decimal("5.1923"))
        self.assertEqual(records[0]["quote_sell"], Decimal("5.1929"))
        self.assertEqual(records[0]["bulletin_type"], "Abertura")
        self.assertEqual(records[0]["parity_buy"], Decimal("1.0"))
        self.assertEqual(records[0]["parity_sell"], Decimal("1.0"))
        self.assertEqual(records[0]["source_url"], self.source_url)
        self.assertEqual(records[0]["extracted_at"], self.extracted_at)

    def test_parse_ptax_timestamp_accepts_variable_fractional_precision(self) -> None:
        parsed = parse_ptax_timestamp("2026-07-01 12:08:12.80803")

        self.assertEqual(parsed, datetime(2026, 7, 1, 12, 8, 12, 808030))

    def test_validate_bcb_ptax_records_rejects_duplicate_keys(self) -> None:
        duplicate_records = [
            {
                "source_name": SOURCE_NAME,
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 10, 11, 12, 55164),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.1923"),
                "quote_sell": Decimal("5.1929"),
                "bulletin_type": "Abertura",
                "parity_buy": Decimal("1.0"),
                "parity_sell": Decimal("1.0"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
            },
            {
                "source_name": SOURCE_NAME,
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 10, 11, 12, 55164),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.1923"),
                "quote_sell": Decimal("5.1929"),
                "bulletin_type": "Abertura",
                "parity_buy": Decimal("1.0"),
                "parity_sell": Decimal("1.0"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
            },
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate PTAX key detected"):
            validate_bcb_ptax_records(duplicate_records)

    def test_write_bcb_ptax_parquet_persists_rows(self) -> None:
        records = [
            {
                "source_name": SOURCE_NAME,
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 10, 11, 12, 55164),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.192300000"),
                "quote_sell": Decimal("5.192900000"),
                "bulletin_type": "Abertura",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = write_bcb_ptax_parquet(
                records=records,
                output_dir=Path(temp_dir),
                currency_code="USD",
                start_date=self.start_date,
                end_date=self.end_date,
                extracted_at=self.extracted_at,
            )

            table = pq.read_table(output_path)

        self.assertEqual(table.num_rows, 1)
        self.assertEqual(table.column("currency_code").to_pylist(), ["USD"])
        self.assertEqual(table.column("bulletin_type").to_pylist(), ["Abertura"])


if __name__ == "__main__":
    unittest.main()
