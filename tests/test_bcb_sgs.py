"""Tests for the BCB SGS bronze ingestion."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from mercado_financeiro.config import BcbSgsSeriesConfig
from mercado_financeiro.ingestion.bcb_sgs import (
    SOURCE_NAME,
    build_bcb_sgs_url,
    transform_bcb_sgs_payload,
    validate_bcb_sgs_records,
)
from mercado_financeiro.storage.bronze_writer import write_bcb_sgs_parquet


class BcbSgsIngestionTests(unittest.TestCase):
    """Exercise transformation, validation and writing logic."""

    def setUp(self) -> None:
        self.series = BcbSgsSeriesConfig(series_id="432", series_name="taxa_selic")
        self.start_date = date(2026, 7, 1)
        self.end_date = date(2026, 7, 3)
        self.extracted_at = datetime(2026, 7, 14, 12, 0, 0, tzinfo=timezone.utc)
        self.source_url = build_bcb_sgs_url(
            series_id=self.series.series_id,
            start_date=self.start_date,
            end_date=self.end_date,
        )

    def test_transform_bcb_sgs_payload_maps_contract_fields(self) -> None:
        payload = [
            {"data": "01/07/2026", "valor": "14.250000"},
            {"data": "02/07/2026", "valor": "14.250000"},
        ]

        records = transform_bcb_sgs_payload(
            payload=payload,
            series=self.series,
            source_url=self.source_url,
            extracted_at=self.extracted_at,
            start_date=self.start_date,
            end_date=self.end_date,
        )

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["source_name"], SOURCE_NAME)
        self.assertEqual(records[0]["series_id"], "432")
        self.assertEqual(records[0]["series_name"], "taxa_selic")
        self.assertEqual(records[0]["reference_date"], date(2026, 7, 1))
        self.assertEqual(records[0]["value"], Decimal("14.250000"))
        self.assertEqual(records[0]["source_url"], self.source_url)
        self.assertEqual(records[0]["extracted_at"], self.extracted_at)
        self.assertEqual(records[0]["extraction_start_date"], self.start_date)
        self.assertEqual(records[0]["extraction_end_date"], self.end_date)

    def test_validate_bcb_sgs_records_rejects_duplicate_keys(self) -> None:
        duplicate_records = [
            {
                "source_name": SOURCE_NAME,
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.25"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
                "extraction_start_date": self.start_date,
                "extraction_end_date": self.end_date,
            },
            {
                "source_name": SOURCE_NAME,
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.25"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
                "extraction_start_date": self.start_date,
                "extraction_end_date": self.end_date,
            },
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate SGS key detected"):
            validate_bcb_sgs_records(duplicate_records)

    def test_write_bcb_sgs_parquet_persists_rows(self) -> None:
        records = [
            {
                "source_name": SOURCE_NAME,
                "series_id": "432",
                "series_name": "taxa_selic",
                "reference_date": date(2026, 7, 1),
                "value": Decimal("14.250000000"),
                "source_url": self.source_url,
                "extracted_at": self.extracted_at,
                "extraction_start_date": self.start_date,
                "extraction_end_date": self.end_date,
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = write_bcb_sgs_parquet(
                records=records,
                output_dir=Path(temp_dir),
                series_id="432",
                start_date=self.start_date,
                end_date=self.end_date,
                extracted_at=self.extracted_at,
            )

            table = pq.read_table(output_path)

        self.assertEqual(table.num_rows, 1)
        self.assertEqual(table.column("series_id").to_pylist(), ["432"])
        self.assertEqual(table.column("series_name").to_pylist(), ["taxa_selic"])


if __name__ == "__main__":
    unittest.main()
