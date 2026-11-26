"""Tests for the raw 50k source dataset, cleaning, and 7-table normalization pipeline."""

from __future__ import annotations

import pandas as pd

from python.clean_data import RAW_SOURCE_FILE, clean_raw_dataset
from python.normalize_tables import build_normalized_tables, validate_normalized_tables


def test_raw_source_dataset_exists_and_has_expected_shape() -> None:
    """Verify the raw 50,000-row CSV exists with 35 source columns."""
    assert RAW_SOURCE_FILE.exists(), f"Missing raw CSV: {RAW_SOURCE_FILE}"
    df = pd.read_csv(RAW_SOURCE_FILE, nrows=5)
    assert df.shape[1] == 35


def test_clean_and_normalize_reproducibility() -> None:
    """Verify cleaning and 7-table normalization execute cleanly and pass reconciliation."""
    cleaned_df, report = clean_raw_dataset(RAW_SOURCE_FILE)
    assert len(cleaned_df) == 50_000
    assert "Max absolute difference      : 0.0000" in report

    tables = build_normalized_tables(cleaned_df)
    validate_normalized_tables(tables)
    assert len(tables["customers"]) == 12_265
    assert len(tables["products"]) == 50
    assert len(tables["discounts"]) == 6
    assert len(tables["orders"]) == 50_000
    assert len(tables["order_items"]) == 50_000
    assert len(tables["payments"]) == 50_000
    assert len(tables["deliveries"]) == 50_000
