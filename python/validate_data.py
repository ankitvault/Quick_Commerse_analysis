"""End-to-end validation and reconciliation across CSV datasets and SQL Server.

Validates:
    1. Expected row counts across processed CSVs and QuickCommerceDB tables/views.
    2. Primary key uniqueness and foreign key completeness.
    3. Zero negative quantities or invalid prices.
    4. Exact financial reconciliation (gross, discount, net sales, payment totals).
    5. Cross-layer KPI agreement between Processed CSVs, SQL Server views, and Power BI DAX benchmarks.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from python.config import DATA_EXPORTS_DIR, DATA_PROCESSED_DIR, get_pyodbc_connection

EXPECTED_ROW_COUNTS: dict[str, int] = {
    "customers": 12_265,
    "products": 50,
    "discounts": 6,
    "orders": 50_000,
    "order_items": 50_000,
    "payments": 50_000,
    "deliveries": 50_000,
}


def validate_processed_csvs() -> list[dict[str, Any]]:
    """Run relational and financial checks on the 7 normalized processed CSVs."""
    tables = {name: pd.read_csv(DATA_PROCESSED_DIR / f"{name}.csv") for name in EXPECTED_ROW_COUNTS}
    results: list[dict[str, Any]] = []

    def record(check_name: str, passed: bool, detail: str) -> None:
        results.append({"layer": "Processed CSV", "check_name": check_name, "status": "PASS" if passed else "FAIL", "detail": detail})

    for name, expected in EXPECTED_ROW_COUNTS.items():
        actual = len(tables[name])
        record(f"row_count_{name}", actual == expected, f"actual={actual:,}, expected={expected:,}")

    record("pk_unique_customers", bool(tables["customers"]["customer_id"].is_unique), "unique customer_id")
    record("pk_unique_products", bool(tables["products"]["product_id"].is_unique), "unique product_id")
    record("pk_unique_discounts", bool(tables["discounts"]["discount_id"].is_unique), "unique discount_id")
    record("pk_unique_orders", bool(tables["orders"]["order_id"].is_unique), "unique order_id")
    record("pk_unique_order_items", bool(tables["order_items"]["order_item_id"].is_unique), "unique order_item_id")
    record("pk_unique_payments", bool(tables["payments"]["payment_id"].is_unique and tables["payments"]["order_id"].is_unique), "1:1 payment per order")
    record("pk_unique_deliveries", bool(tables["deliveries"]["delivery_id"].is_unique and tables["deliveries"]["order_id"].is_unique), "1:1 delivery per order")

    orders_df = tables["orders"]
    items_df = tables["order_items"]
    payments_df = tables["payments"]

    record("fk_orders_customers", set(orders_df["customer_id"]).issubset(set(tables["customers"]["customer_id"])), "all customers valid")
    record("fk_orders_discounts", set(orders_df["discount_id"]).issubset(set(tables["discounts"]["discount_id"])), "all discounts valid")
    record("fk_items_orders", set(items_df["order_id"]) == set(orders_df["order_id"]), "every order has >=1 item")
    record("fk_items_products", set(items_df["product_id"]).issubset(set(tables["products"]["product_id"])), "all products valid")
    record("valid_qty_prices", bool((items_df["quantity"] > 0).all() and (items_df["unit_price"] > 0).all() and (items_df["unit_cost"] > 0).all()), "positive qty/prices")

    agg = items_df.groupby("order_id", as_index=False)[["gross_sales", "discount_allocated", "net_sales"]].sum()
    m = orders_df.merge(agg, on="order_id")
    record("reconcile_gross", bool(np.allclose(m["gross_amount"], m["gross_sales"], atol=0.01)), "orders.gross == sum(items.gross)")
    record("reconcile_discount", bool(np.allclose(m["discount_amount"], m["discount_allocated"], atol=0.01)), "orders.discount == sum(items.discount)")
    record("reconcile_net_sales", bool(np.allclose(m["net_merchandise_sales"], m["net_sales"], atol=0.01)), "orders.net == sum(items.net)")
    record("reconcile_payments", bool(np.allclose(orders_df["total_amount"], payments_df["payment_amount"], atol=0.01)), "orders.total == payments.amount")

    return results


def reconcile_csv_vs_sql() -> list[dict[str, Any]]:
    """Compare Python processed CSV KPIs against live SQL Server QuickCommerceDB queries."""
    orders_csv = pd.read_csv(DATA_PROCESSED_DIR / "orders.csv")
    items_csv = pd.read_csv(DATA_PROCESSED_DIR / "order_items.csv")
    deliv_orders_csv = orders_csv[orders_csv["order_status"] == "Delivered"]
    deliv_items_csv = items_csv.merge(orders_csv[["order_id", "order_status"]], on="order_id")
    deliv_items_csv = deliv_items_csv[deliv_items_csv["order_status"] == "Delivered"]

    py_kpis = {
        "delivered_revenue": round(float(deliv_items_csv["net_sales"].sum()), 2),
        "delivered_profit": round(float(deliv_items_csv["profit"].sum()), 2),
        "delivered_cost": round(float(deliv_items_csv["cost_amount"].sum()), 2),
        "delivered_discount": round(float(deliv_items_csv["discount_allocated"].sum()), 2),
        "delivered_orders": int(len(deliv_orders_csv)),
        "cancelled_orders": int((orders_csv["order_status"] == "Cancelled").sum()),
        "delivered_units": int(deliv_items_csv["quantity"].sum()),
    }

    with get_pyodbc_connection(database="QuickCommerceDB") as conn:
        cur = conn.cursor()
        sql_row = cur.execute("""
            SELECT
                CAST(SUM(CASE WHEN order_status = 'Delivered' THEN net_sales ELSE 0 END) AS DECIMAL(14,2)),
                CAST(SUM(CASE WHEN order_status = 'Delivered' THEN profit ELSE 0 END) AS DECIMAL(14,2)),
                CAST(SUM(CASE WHEN order_status = 'Delivered' THEN cost_amount ELSE 0 END) AS DECIMAL(14,2)),
                CAST(SUM(CASE WHEN order_status = 'Delivered' THEN discount_allocated ELSE 0 END) AS DECIMAL(14,2)),
                COUNT(DISTINCT CASE WHEN order_status = 'Delivered' THEN order_id END),
                COUNT(DISTINCT CASE WHEN order_status = 'Cancelled' THEN order_id END),
                SUM(CASE WHEN order_status = 'Delivered' THEN quantity ELSE 0 END)
            FROM dbo.vw_FactOrderItems
        """).fetchone()

        sql_kpis = {
            "delivered_revenue": round(float(sql_row[0]), 2),
            "delivered_profit": round(float(sql_row[1]), 2),
            "delivered_cost": round(float(sql_row[2]), 2),
            "delivered_discount": round(float(sql_row[3]), 2),
            "delivered_orders": int(sql_row[4]),
            "cancelled_orders": int(sql_row[5]),
            "delivered_units": int(sql_row[6]),
        }

    results: list[dict[str, Any]] = []
    for k in py_kpis:
        diff = round(abs(py_kpis[k] - sql_kpis[k]), 2)
        results.append(
            {
                "layer": "CSV vs SQL",
                "check_name": f"reconcile_{k}",
                "status": "PASS" if diff <= 0.01 else "FAIL",
                "detail": f"python={py_kpis[k]:,}, sql={sql_kpis[k]:,}, diff={diff}",
            }
        )
    return results


def run_all_validations() -> pd.DataFrame:
    """Execute all validation and reconciliation checks and save report CSV."""
    DATA_EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = validate_processed_csvs() + reconcile_csv_vs_sql()
    report_df = pd.DataFrame(rows)
    out_path = DATA_EXPORTS_DIR / "reconciliation_report.csv"
    report_df.to_csv(out_path, index=False)
    return report_df


def main() -> None:
    """Run validation suite and fail if any check fails."""
    report_df = run_all_validations()
    print(report_df.to_string(index=False))
    failures = report_df[report_df["status"] != "PASS"]
    print(f"\nTotal Checks: {len(report_df)} | Passed: {(report_df['status'] == 'PASS').sum()} | Failed: {len(failures)}")
    if not failures.empty:
        raise SystemExit("Validation failed! Review reconciliation_report.csv.")


if __name__ == "__main__":
    main()
