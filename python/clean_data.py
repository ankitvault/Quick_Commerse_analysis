"""Clean and validate the raw 50,000-row quick-commerce CSV dataset.

Reads data/raw/quick_commerce_analytics_50000_rows.csv without modifying it,
runs duplicate, missing-value, dtype, financial-reconciliation, and IQR outlier
checks, writes the cleaned staging dataset to data/processed/quick_commerce_cleaned.csv,
and saves a detailed data-quality report to reports/business_insights/data_quality_report.txt.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from python.config import (
    DATA_PROCESSED_DIR,
    DATA_RAW_DIR,
    REPORTS_INSIGHTS_DIR,
)

RAW_SOURCE_FILE: Path = DATA_RAW_DIR / "quick_commerce_analytics_50000_rows.csv"
CLEANED_OUTPUT_FILE: Path = DATA_PROCESSED_DIR / "quick_commerce_cleaned.csv"
QUALITY_REPORT_FILE: Path = REPORTS_INSIGHTS_DIR / "data_quality_report.txt"


def inspect_outliers_iqr(df: pd.DataFrame, columns: list[str]) -> list[str]:
    """Identify statistical outliers using the 1.5*IQR rule without deleting valid orders."""
    lines: list[str] = []
    for col in columns:
        series = df[col].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_count = int(((series < lower) | (series > upper)).sum())
        pct = (outlier_count / len(series)) * 100.0 if len(series) else 0.0
        lines.append(
            f"  - {col:<26}: Q1={q1:,.2f}, Q3={q3:,.2f}, IQR={iqr:,.2f}, "
            f"bounds=[{lower:,.2f}, {upper:,.2f}], outliers={outlier_count:,} ({pct:.2f}%) [retained]"
        )
    return lines


def clean_raw_dataset(raw_path: Path = RAW_SOURCE_FILE) -> tuple[pd.DataFrame, str]:
    """Load, validate, standardize, and audit the raw quick-commerce CSV."""
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {raw_path}")

    df = pd.read_csv(raw_path)
    initial_rows = len(df)

    # 1. Strip accidental whitespace in string columns
    str_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    for col in str_cols:
        df[col] = df[col].astype("string").str.strip()

    # 2. Duplicate detection on order_id and full rows
    exact_dup_rows = int(df.duplicated().sum())
    dup_order_ids = int(df["order_id"].duplicated().sum())
    if exact_dup_rows > 0:
        df = df.drop_duplicates().reset_index(drop=True)
    if dup_order_ids > 0:
        df = df.drop_duplicates(subset=["order_id"], keep="first").reset_index(drop=True)

    # 3. Missing value analysis before standardization
    null_counts = df.isnull().sum()
    non_zero_nulls = null_counts[null_counts > 0]

    # 4. Date & time parsing and validation
    parsed_dates = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
    invalid_dates = int(parsed_dates.isnull().sum())
    parsed_times = pd.to_datetime(df["order_time"], format="%H:%M:%S", errors="coerce")
    invalid_times = int(parsed_times.isnull().sum())

    df["order_date"] = parsed_dates.dt.strftime("%Y-%m-%d")
    df["order_time"] = parsed_times.dt.strftime("%H:%M:%S")
    df["order_datetime"] = df["order_date"] + " " + df["order_time"]

    # 5. Numeric validation & rounding
    int_cols = [
        "quantity",
        "estimated_delivery_minutes",
        "actual_delivery_minutes",
        "inventory_stock",
        "wastage_quantity",
    ]
    float_cols = [
        "mrp",
        "unit_cost_price",
        "unit_selling_price",
        "discount_amount",
        "delivery_fee",
        "surge_fee",
        "packaging_fee",
        "tax_amount",
        "total_amount",
        "delivery_distance_km",
        "customer_rating",
        "delivery_rating",
    ]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="raise").astype("int64")
    for col in float_cols:
        df[col] = pd.to_numeric(df[col], errors="raise").round(2)

    # Validate non-negative / positive business constraints
    invalid_qty = int((df["quantity"] <= 0).sum())
    invalid_prices = int(((df["unit_selling_price"] <= 0) | (df["unit_cost_price"] <= 0) | (df["mrp"] <= 0)).sum())
    selling_above_mrp = int((df["unit_selling_price"] > df["mrp"]).sum())
    negative_fees = int(
        (
            (df["discount_amount"] < 0)
            | (df["delivery_fee"] < 0)
            | (df["surge_fee"] < 0)
            | (df["packaging_fee"] < 0)
            | (df["tax_amount"] < 0)
            | (df["total_amount"] < 0)
        ).sum()
    )

    # 6. Financial formula audit:
    # In the raw file, discount_amount is stored per unit:
    # line_discount_total = quantity * discount_amount
    # expected_total = quantity * (unit_selling_price - discount_amount) + fees + tax
    expected_total = (
        df["quantity"] * (df["unit_selling_price"] - df["discount_amount"])
        + df["delivery_fee"]
        + df["surge_fee"]
        + df["packaging_fee"]
        + df["tax_amount"]
    ).round(2)
    total_mismatch_count = int(((df["total_amount"] - expected_total).abs() > 0.02).sum())
    max_total_diff = float((df["total_amount"] - expected_total).abs().max())

    # Standardize coupon_code: keep 'NONE' explicit in staging, SQL will map 'NONE' -> NULL discount_id
    df["coupon_code"] = df["coupon_code"].fillna("NONE")

    # 7. Outlier investigation (IQR)
    iqr_lines = inspect_outliers_iqr(
        df,
        [
            "quantity",
            "unit_selling_price",
            "discount_amount",
            "total_amount",
            "delivery_distance_km",
            "actual_delivery_minutes",
        ],
    )

    # 8. Build Data Quality Report
    report_lines = [
        "=" * 72,
        "QUICK COMMERCE RAW DATASET — DATA QUALITY & CLEANING REPORT",
        "=" * 72,
        f"Source File            : {raw_path.name}",
        f"Initial Row Count      : {initial_rows:,}",
        f"Final Cleaned Row Count: {len(df):,}",
        f"Column Count           : {df.shape[1]}",
        f"Date Coverage          : {df['order_date'].min()} to {df['order_date'].max()}",
        "",
        "1. DUPLICATE CHECK",
        f"   - Exact duplicate rows removed : {exact_dup_rows:,}",
        f"   - Duplicate order_id removed   : {dup_order_ids:,}",
        "",
        "2. MISSING VALUE ANALYSIS (Legitimate Nulls Retained)",
    ]
    if non_zero_nulls.empty:
        report_lines.append("   - No missing values detected.")
    else:
        for col_name, cnt in non_zero_nulls.items():
            pct = (cnt / len(df)) * 100.0
            report_lines.append(f"   - {col_name:<22}: {cnt:,} nulls ({pct:.2f}%)")

    report_lines.extend(
        [
            "",
            "3. DATA TYPE & NUMERICAL VALIDATION",
            f"   - Invalid order_date values    : {invalid_dates:,}",
            f"   - Invalid order_time values    : {invalid_times:,}",
            f"   - Quantity <= 0                : {invalid_qty:,}",
            f"   - Price/Cost/MRP <= 0          : {invalid_prices:,}",
            f"   - Selling price > MRP          : {selling_above_mrp:,}",
            f"   - Negative fees/discounts      : {negative_fees:,}",
            "",
            "4. FINANCIAL RECONCILIATION AUDIT",
            "   - Formula: total_amount == qty*(unit_selling_price - discount_amount) + delivery + surge + packaging + tax",
            f"   - Rows with diff > 0.02        : {total_mismatch_count:,}",
            f"   - Max absolute difference      : {max_total_diff:.4f}",
            "",
            "5. OUTLIER INVESTIGATION (1.5 * IQR Rule — Valid Transactions Retained)",
            *iqr_lines,
            "",
            "6. ENTITY CARDINALITY SUMMARY",
            f"   - Unique order_id              : {df['order_id'].nunique():,}",
            f"   - Unique customer_id           : {df['customer_id'].nunique():,}",
            f"   - Unique product_id            : {df['product_id'].nunique():,}",
            f"   - Unique coupon_code           : {df['coupon_code'].nunique():,} {sorted(df['coupon_code'].unique().tolist())}",
            f"   - Unique city                  : {df['city'].nunique():,} {sorted(df['city'].unique().tolist())}",
            f"   - Unique store_id              : {df['store_id'].nunique():,}",
            "=" * 72,
        ]
    )

    return df, "\n".join(report_lines)


def main() -> None:
    """Clean raw dataset, write processed CSV, and save the data-quality report."""
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_INSIGHTS_DIR.mkdir(parents=True, exist_ok=True)

    cleaned_df, report_text = clean_raw_dataset()
    cleaned_df.to_csv(CLEANED_OUTPUT_FILE, index=False)
    QUALITY_REPORT_FILE.write_text(report_text + "\n", encoding="utf-8")

    print(report_text)
    print(f"\nSaved cleaned staging CSV -> {CLEANED_OUTPUT_FILE}")
    print(f"Saved quality report      -> {QUALITY_REPORT_FILE}")


if __name__ == "__main__":
    main()
