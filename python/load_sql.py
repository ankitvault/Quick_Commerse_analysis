"""Load the 7 normalized processed CSV tables into Microsoft SQL Server (QuickCommerceDB).

Load order (parent -> child):
    1. customers
    2. products
    3. discounts
    4. orders
    5. order_items
    6. payments
    7. deliveries

Features:
- Uses pyodbc fast_executemany batch inserts inside explicit transactions.
- Converts NaN / pd.NA values cleanly to SQL NULL.
- Safe to rerun: never appends duplicate rows if tables are already populated.
- Provides an explicit --reset option with confirmation before deleting data.
- Verifies post-load SQL row counts and foreign-key integrity.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from python.config import DATA_PROCESSED_DIR, get_pyodbc_connection, get_sql_config

LOAD_ORDER: list[tuple[str, list[str]]] = [
    (
        "customers",
        ["customer_id", "customer_segment", "primary_city", "first_order_date"],
    ),
    (
        "products",
        [
            "product_id",
            "product_name",
            "brand",
            "category",
            "sub_category",
            "mrp",
            "unit_cost_price",
            "unit_selling_price",
        ],
    ),
    (
        "discounts",
        [
            "discount_id",
            "coupon_code",
            "discount_type",
            "discount_value",
            "campaign_name",
            "start_date",
            "end_date",
        ],
    ),
    (
        "orders",
        [
            "order_id",
            "customer_id",
            "order_datetime",
            "order_date",
            "order_time",
            "city",
            "store_id",
            "discount_id",
            "coupon_code",
            "order_channel",
            "order_status",
            "total_quantity",
            "gross_amount",
            "discount_amount",
            "net_merchandise_sales",
            "delivery_fee",
            "surge_fee",
            "packaging_fee",
            "tax_amount",
            "total_amount",
            "customer_rating",
        ],
    ),
    (
        "order_items",
        [
            "order_item_id",
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "unit_cost",
            "gross_sales",
            "discount_allocated",
            "net_sales",
            "cost_amount",
            "profit",
            "inventory_stock",
            "wastage_quantity",
        ],
    ),
    (
        "payments",
        [
            "payment_id",
            "order_id",
            "payment_method",
            "payment_status",
            "payment_amount",
            "transaction_datetime",
        ],
    ),
    (
        "deliveries",
        [
            "delivery_id",
            "order_id",
            "delivery_partner_id",
            "delivery_distance_km",
            "promised_delivery_minutes",
            "delivery_minutes",
            "delivery_status",
            "order_hour",
            "delay_minutes",
            "delivery_rating",
        ],
    ),
]

DELETE_ORDER: list[str] = [
    "deliveries",
    "payments",
    "order_items",
    "orders",
    "discounts",
    "products",
    "customers",
]

BATCH_SIZE: int = 2_500


def _df_to_sql_rows(df: pd.DataFrame, columns: list[str]) -> list[tuple[Any, ...]]:
    """Convert DataFrame columns to Python tuples with None for missing/NA values."""
    sub = df[columns].copy()
    records: list[tuple[Any, ...]] = []
    for row in sub.itertuples(index=False, name=None):
        cleaned = tuple(None if pd.isna(val) else (val.item() if hasattr(val, "item") else val) for val in row)
        records.append(cleaned)
    return records


def verify_connection() -> None:
    """Verify SQL Server connectivity and confirm target tables exist."""
    cfg = get_sql_config()
    with get_pyodbc_connection(database=cfg.database) as conn:
        cur = conn.cursor()
        db_name, version = cur.execute("SELECT DB_NAME(), @@VERSION").fetchone()
        first_line_ver = str(version).splitlines()[0]
        print(f"Connected to SQL Server -> Database: {db_name} | {first_line_ver}")

        existing_tables = {
            r[0]
            for r in cur.execute(
                "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"
            ).fetchall()
        }
        missing = [tbl for tbl, _ in LOAD_ORDER if tbl not in existing_tables]
        if missing:
            raise RuntimeError(
                f"Missing SQL tables in {cfg.database}: {missing}. Run sql/02_create_tables.sql first."
            )


def reset_tables(confirm_yes: bool = False) -> None:
    """Delete all rows in reverse FK order after explicit user confirmation."""
    if not confirm_yes:
        reply = input(
            "WARNING: --reset will DELETE all rows from all 7 tables in QuickCommerceDB. "
            "Type YES to continue: "
        ).strip()
        if reply != "YES":
            raise SystemExit("Reset aborted by user. No data was deleted.")

    with get_pyodbc_connection() as conn:
        cur = conn.cursor()
        try:
            for tbl in DELETE_ORDER:
                cur.execute(f"DELETE FROM dbo.{tbl};")
            conn.commit()
            print("All 7 tables cleared in child-to-parent order.")
        except Exception:
            conn.rollback()
            raise


def load_all_tables(processed_dir: Path = DATA_PROCESSED_DIR) -> dict[str, int]:
    """Load all 7 processed CSVs safely into SQL Server and return verified row counts."""
    verify_connection()

    loaded_counts: dict[str, int] = {}
    with get_pyodbc_connection() as conn:
        cur = conn.cursor()
        cur.fast_executemany = True

        for table_name, columns in LOAD_ORDER:
            csv_path = processed_dir / f"{table_name}.csv"
            if not csv_path.exists():
                raise FileNotFoundError(
                    f"Processed CSV missing: {csv_path}. Run python -m python.normalize_tables first."
                )

            df = pd.read_csv(csv_path)
            expected_rows = len(df)

            current_count = int(cur.execute(f"SELECT COUNT(*) FROM dbo.{table_name};").fetchone()[0])
            if current_count == expected_rows:
                print(f"  {table_name:<14} -> already has {current_count:,} rows (skipped, no duplicates).")
                loaded_counts[table_name] = current_count
                continue
            if current_count > 0:
                raise RuntimeError(
                    f"Table dbo.{table_name} has {current_count:,} rows (expected {expected_rows:,}). "
                    "Rerun with --reset to perform a clean reload."
                )

            placeholders = ", ".join(["?"] * len(columns))
            col_list = ", ".join(columns)
            insert_sql = f"INSERT INTO dbo.{table_name} ({col_list}) VALUES ({placeholders});"
            rows = _df_to_sql_rows(df, columns)

            try:
                for start in range(0, len(rows), BATCH_SIZE):
                    cur.executemany(insert_sql, rows[start : start + BATCH_SIZE])
                conn.commit()
            except Exception:
                conn.rollback()
                raise

            verified_count = int(cur.execute(f"SELECT COUNT(*) FROM dbo.{table_name};").fetchone()[0])
            loaded_counts[table_name] = verified_count
            print(f"  {table_name:<14} -> inserted {verified_count:,} rows.")

    return loaded_counts


def verify_foreign_keys() -> None:
    """Run SQL-side orphan checks across every foreign-key relationship."""
    fk_checks = [
        (
            "orders -> customers",
            "SELECT COUNT(*) FROM dbo.orders o LEFT JOIN dbo.customers c ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL",
        ),
        (
            "orders -> discounts",
            "SELECT COUNT(*) FROM dbo.orders o LEFT JOIN dbo.discounts d ON o.discount_id = d.discount_id WHERE d.discount_id IS NULL",
        ),
        (
            "order_items -> orders",
            "SELECT COUNT(*) FROM dbo.order_items oi LEFT JOIN dbo.orders o ON oi.order_id = o.order_id WHERE o.order_id IS NULL",
        ),
        (
            "order_items -> products",
            "SELECT COUNT(*) FROM dbo.order_items oi LEFT JOIN dbo.products p ON oi.product_id = p.product_id WHERE p.product_id IS NULL",
        ),
        (
            "payments -> orders",
            "SELECT COUNT(*) FROM dbo.payments p LEFT JOIN dbo.orders o ON p.order_id = o.order_id WHERE o.order_id IS NULL",
        ),
        (
            "deliveries -> orders",
            "SELECT COUNT(*) FROM dbo.deliveries d LEFT JOIN dbo.orders o ON d.order_id = o.order_id WHERE o.order_id IS NULL",
        ),
    ]

    with get_pyodbc_connection() as conn:
        cur = conn.cursor()
        print("\nSQL Foreign-Key Integrity Verification:")
        for label, query in fk_checks:
            orphans = int(cur.execute(query).fetchone()[0])
            if orphans != 0:
                raise AssertionError(f"FK check failed for {label}: {orphans} orphaned rows.")
            print(f"  [PASS] {label:<26} -> 0 orphan rows")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for safe SQL loading."""
    parser = argparse.ArgumentParser(description="Load Quick Commerce CSV tables into SQL Server.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing rows from all 7 tables before reloading (prompts for confirmation).",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Non-interactive confirmation flag when paired with --reset.",
    )
    return parser.parse_args()


def main() -> None:
    """Entry point for loading and verifying QuickCommerceDB."""
    args = parse_args()
    if args.reset:
        reset_tables(confirm_yes=args.yes)

    print("\nLoading 7 normalized tables into QuickCommerceDB...")
    print("-" * 68)
    counts = load_all_tables()
    print("-" * 68)
    verify_foreign_keys()
    print("\nSQL Server Load & Integrity Verification COMPLETE:", counts)


if __name__ == "__main__":
    main()
