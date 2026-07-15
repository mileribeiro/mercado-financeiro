"""Tests for the first macro/market gold dataset."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from mercado_financeiro.gold.macro_market_daily import (
    build_macro_market_daily_records,
    write_macro_market_daily_gold,
)


class MacroMarketDailyGoldTests(unittest.TestCase):
    """Exercise the PTAX/Selic gold integration rules."""

    def setUp(self) -> None:
        self.transformed_at = datetime(2026, 7, 15, 3, 0, 0, tzinfo=timezone.utc)

    def test_build_macro_market_daily_records_keeps_ptax_dates_without_selic(self) -> None:
        ptax_records = [
            {
                "currency_code": "USD",
                "quote_date": date(2026, 7, 1),
                "quote_buy": Decimal("5.194400000"),
                "quote_sell": Decimal("5.195000000"),
                "source_file_path": "ptax.parquet",
            },
            {
                "currency_code": "USD",
                "quote_date": date(2026, 7, 2),
                "quote_buy": Decimal("5.193900000"),
                "quote_sell": Decimal("5.194500000"),
                "source_file_path": "ptax.parquet",
            },
        ]
        sgs_records = [
            {
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_file_path": "sgs.parquet",
            }
        ]

        gold_records = build_macro_market_daily_records(
            ptax_records=ptax_records,
            sgs_records=sgs_records,
            transformed_at=self.transformed_at,
        )

        self.assertEqual(len(gold_records), 2)
        self.assertTrue(gold_records[0]["has_selic"])
        self.assertEqual(gold_records[0]["selic"], Decimal("14.250000000"))
        self.assertFalse(gold_records[1]["has_selic"])
        self.assertIsNone(gold_records[1]["selic"])
        self.assertEqual(gold_records[1]["selic_series_id"], "432")

    def test_write_macro_market_daily_gold_persists_rows(self) -> None:
        gold_records = [
            {
                "reference_date": date(2026, 7, 1),
                "ptax_currency_code": "USD",
                "ptax_usd_buy": Decimal("5.194400000"),
                "ptax_usd_sell": Decimal("5.195000000"),
                "selic_series_id": "432",
                "selic_series_name": "taxa_selic",
                "selic": Decimal("14.250000000"),
                "has_ptax": True,
                "has_selic": True,
                "ptax_source_file_path": "ptax.parquet",
                "sgs_source_file_path": "sgs.parquet",
                "transformed_at": self.transformed_at,
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = write_macro_market_daily_gold(
                records=gold_records,
                output_root=Path(temp_dir),
                currency_code="USD",
                series_id="432",
                transformed_at=self.transformed_at,
            )

            table = pq.read_table(output_path)

        self.assertEqual(table.num_rows, 1)
        self.assertEqual(table.column("ptax_currency_code").to_pylist(), ["USD"])
        self.assertEqual(table.column("selic_series_id").to_pylist(), ["432"])


if __name__ == "__main__":
    unittest.main()
