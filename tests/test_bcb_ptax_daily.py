"""Tests for the BCB PTAX daily silver transformation."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from mercado_financeiro.silver.bcb_ptax_daily import (
    SELECTION_RULE_FECHAMENTO,
    SELECTION_RULE_LATEST,
    normalize_bulletin_type,
    transform_bcb_ptax_to_daily_silver,
    write_bcb_ptax_daily_silver,
)


class BcbPtaxDailySilverTests(unittest.TestCase):
    """Exercise the daily PTAX silver business rules."""

    def setUp(self) -> None:
        self.transformed_at = datetime(2026, 7, 15, 2, 0, 0, tzinfo=timezone.utc)
        self.source_file_path = "data/bronze/bcb_ptax/example.parquet"

    def test_transform_prefers_fechamento_when_available(self) -> None:
        bronze_records = [
            {
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 10, 0, 0),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.190000000"),
                "quote_sell": Decimal("5.191000000"),
                "bulletin_type": "Abertura",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
            {
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 13, 0, 0),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.200000000"),
                "quote_sell": Decimal("5.201000000"),
                "bulletin_type": "Fechamento",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
        ]

        silver_records = transform_bcb_ptax_to_daily_silver(
            bronze_records=bronze_records,
            source_file_path=self.source_file_path,
            transformed_at=self.transformed_at,
        )

        self.assertEqual(len(silver_records), 1)
        self.assertEqual(silver_records[0]["bulletin_type"], "fechamento")
        self.assertEqual(silver_records[0]["selection_rule"], SELECTION_RULE_FECHAMENTO)
        self.assertEqual(silver_records[0]["quote_buy"], Decimal("5.200000000"))

    def test_transform_falls_back_to_latest_quote_when_no_fechamento_exists(self) -> None:
        bronze_records = [
            {
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 10, 0, 0),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.190000000"),
                "quote_sell": Decimal("5.191000000"),
                "bulletin_type": "Abertura",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
            {
                "currency_code": "USD",
                "quote_timestamp": datetime(2026, 7, 1, 12, 30, 0),
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.195000000"),
                "quote_sell": Decimal("5.196000000"),
                "bulletin_type": "Intermediário",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
        ]

        silver_records = transform_bcb_ptax_to_daily_silver(
            bronze_records=bronze_records,
            source_file_path=self.source_file_path,
            transformed_at=self.transformed_at,
        )

        self.assertEqual(len(silver_records), 1)
        self.assertEqual(silver_records[0]["bulletin_type"], "intermediario")
        self.assertEqual(silver_records[0]["selection_rule"], SELECTION_RULE_LATEST)
        self.assertEqual(silver_records[0]["quote_timestamp"], datetime(2026, 7, 1, 12, 30, 0))

    def test_normalize_bulletin_type_removes_accents(self) -> None:
        self.assertEqual(normalize_bulletin_type("Intermediário"), "intermediario")

    def test_write_bcb_ptax_daily_silver_persists_rows(self) -> None:
        silver_records = [
            {
                "source_name": "bcb_ptax",
                "currency_code": "USD",
                "quote_date": date(2026, 7, 1),
                "quote_timestamp": datetime(2026, 7, 1, 13, 0, 0),
                "quote_buy": Decimal("5.200000000"),
                "quote_sell": Decimal("5.201000000"),
                "bulletin_type": "fechamento",
                "parity_buy": Decimal("1.000000000"),
                "parity_sell": Decimal("1.000000000"),
                "selection_rule": SELECTION_RULE_FECHAMENTO,
                "source_file_path": self.source_file_path,
                "transformed_at": self.transformed_at,
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = write_bcb_ptax_daily_silver(
                records=silver_records,
                output_root=Path(temp_dir),
                currency_code="USD",
                transformed_at=self.transformed_at,
            )

            table = pq.read_table(output_path)

        self.assertEqual(table.num_rows, 1)
        self.assertEqual(table.column("currency_code").to_pylist(), ["USD"])
        self.assertEqual(table.column("selection_rule").to_pylist(), [SELECTION_RULE_FECHAMENTO])


if __name__ == "__main__":
    unittest.main()

