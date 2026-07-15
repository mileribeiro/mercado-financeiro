"""Tests for the BCB SGS daily silver transformation."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from mercado_financeiro.silver.bcb_sgs_daily import (
    transform_bcb_sgs_to_daily_silver,
    write_bcb_sgs_daily_silver,
)


class BcbSgsDailySilverTests(unittest.TestCase):
    """Exercise the SGS daily silver transformation."""

    def setUp(self) -> None:
        self.transformed_at = datetime(2026, 7, 15, 2, 30, 0, tzinfo=timezone.utc)
        self.source_file_path = "data/bronze/bcb_sgs/example.parquet"

    def test_transform_bcb_sgs_to_daily_silver_maps_contract_fields(self) -> None:
        bronze_records = [
            {
                "series_id": "432",
                "series_name": "Taxa_Selic ",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            }
        ]

        silver_records = transform_bcb_sgs_to_daily_silver(
            bronze_records=bronze_records,
            source_file_path=self.source_file_path,
            transformed_at=self.transformed_at,
        )

        self.assertEqual(len(silver_records), 1)
        self.assertEqual(silver_records[0]["source_name"], "bcb_sgs")
        self.assertEqual(silver_records[0]["series_id"], "432")
        self.assertEqual(silver_records[0]["series_name"], "taxa_selic")
        self.assertEqual(silver_records[0]["reference_date"], date(2026, 7, 1))
        self.assertEqual(silver_records[0]["value"], Decimal("14.250000000"))
        self.assertEqual(silver_records[0]["source_file_path"], self.source_file_path)
        self.assertEqual(silver_records[0]["transformed_at"], self.transformed_at)

    def test_transform_rejects_duplicate_series_date(self) -> None:
        bronze_records = [
            {
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
            {
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_url": "https://example.com",
                "extracted_at": self.transformed_at,
            },
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate SGS key detected"):
            transform_bcb_sgs_to_daily_silver(
                bronze_records=bronze_records,
                source_file_path=self.source_file_path,
                transformed_at=self.transformed_at,
            )

    def test_write_bcb_sgs_daily_silver_persists_rows(self) -> None:
        silver_records = [
            {
                "source_name": "bcb_sgs",
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_file_path": self.source_file_path,
                "transformed_at": self.transformed_at,
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = write_bcb_sgs_daily_silver(
                records=silver_records,
                output_root=Path(temp_dir),
                series_id="432",
                transformed_at=self.transformed_at,
            )

            table = pq.read_table(output_path)

        self.assertEqual(table.num_rows, 1)
        self.assertEqual(table.column("series_id").to_pylist(), ["432"])
        self.assertEqual(table.column("series_name").to_pylist(), ["taxa_selic"])


if __name__ == "__main__":
    unittest.main()
