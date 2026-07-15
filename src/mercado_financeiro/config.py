"""Project configuration helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path


BRONZE_ROOT = Path("data/bronze")
SILVER_ROOT = Path("data/silver")
GOLD_ROOT = Path("data/gold")


@dataclass(frozen=True)
class BcbSgsSeriesConfig:
    """Static metadata for one SGS series."""

    series_id: str
    series_name: str


@dataclass(frozen=True)
class BcbSgsIngestionConfig:
    """Runtime configuration for the BCB SGS bronze ingestion."""

    series: BcbSgsSeriesConfig
    start_date: date
    end_date: date
    bronze_root: Path = BRONZE_ROOT

    @property
    def dataset_name(self) -> str:
        return "bcb_sgs"

    @property
    def output_dir(self) -> Path:
        return self.bronze_root / self.dataset_name


@dataclass(frozen=True)
class BcbPtaxCurrencyConfig:
    """Static metadata for one PTAX currency extraction."""

    currency_code: str


@dataclass(frozen=True)
class BcbPtaxIngestionConfig:
    """Runtime configuration for the BCB PTAX bronze ingestion."""

    currency: BcbPtaxCurrencyConfig
    start_date: date
    end_date: date
    bronze_root: Path = BRONZE_ROOT

    @property
    def dataset_name(self) -> str:
        return "bcb_ptax"

    @property
    def output_dir(self) -> Path:
        return self.bronze_root / self.dataset_name


DEFAULT_BCB_SGS_SERIES = BcbSgsSeriesConfig(
    series_id="432",
    series_name="taxa_selic",
)
DEFAULT_BCB_PTAX_CURRENCY = BcbPtaxCurrencyConfig(currency_code="USD")


def build_bcb_sgs_run_filename(series_id: str, start_date: date, end_date: date) -> str:
    """Create a deterministic file name for one SGS extraction run."""

    return f"bcb_sgs_{series_id}_{start_date.isoformat()}_{end_date.isoformat()}.parquet"


def build_bcb_ptax_run_filename(
    currency_code: str, start_date: date, end_date: date
) -> str:
    """Create a deterministic file name for one PTAX extraction run."""

    return f"bcb_ptax_{currency_code}_{start_date.isoformat()}_{end_date.isoformat()}.parquet"


def build_bcb_ptax_daily_run_filename(currency_code: str) -> str:
    """Create a deterministic file name for one PTAX silver daily dataset."""

    return f"bcb_ptax_daily_{currency_code}.parquet"


def build_bcb_sgs_daily_run_filename(series_id: str) -> str:
    """Create a deterministic file name for one SGS silver daily dataset."""

    return f"bcb_sgs_daily_{series_id}.parquet"


def build_macro_market_daily_run_filename(currency_code: str, series_id: str) -> str:
    """Create a deterministic file name for the first gold dataset."""

    return f"macro_market_daily_{currency_code}_{series_id}.parquet"


def utc_now() -> datetime:
    """Return the current timestamp in UTC."""

    return datetime.now(timezone.utc).replace(microsecond=0)
