"""Tests for data cleaning, 7-table normalization, and data quality rules."""

from __future__ import annotations

import pandas as pd

from python.config import DATA_PROCESSED_DIR
from python.validate_data import validate_processed_csvs


def test_all_seven_processed_tables_pass_quality_checks() -> None:
    """Verify all 23 processed CSV PK, FK, count, and financial reconciliation checks pass."""
    results = validate_processed_csvs()
    failures = [r for r in results if r["status"] != "PASS"]
    assert not failures, f"Data quality failures detected: {failures}"


def test_legitimate_nulls_policy() -> None:
    """Verify cancelled deliveries have NULL minutes/delays and delivered orders are non-null."""
    deliveries = pd.read_csv(DATA_PROCESSED_DIR / "deliveries.csv")
    cancelled = deliveries[deliveries["delivery_status"] == "Cancelled"]
    completed = deliveries[deliveries["delivery_status"] != "Cancelled"]

    assert cancelled["delivery_minutes"].isna().all()
    assert cancelled["delay_minutes"].isna().all()
    assert completed["delivery_minutes"].notna().all()
    assert completed["delay_minutes"].notna().all()
