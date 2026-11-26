"""Normalize the cleaned 50,000-row quick-commerce dataset into 7 relational CSV tables.

Reads data/processed/quick_commerce_cleaned.csv and writes 7 normalized tables
to data/processed/:
    1. customers.csv   (unique customer_id)
    2. products.csv    (unique product_id)
    3. discounts.csv   (coupon campaigns derived from raw coupon_code)
    4. orders.csv      (order header + fees/taxes + order status)
    5. order_items.csv (product line items + gross/discount/net/cost/profit)
    6. payments.csv    (1:1 payment records per order)
    7. deliveries.csv  (1:1 delivery SLA & timing records per order)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from python.config import DATA_PROCESSED_DIR

CLEANED_INPUT_FILE: Path = DATA_PROCESSED_DIR / "quick_commerce_cleaned.csv"

COUPON_METADATA: dict[str, dict[str, str | float]] = {
    "NONE": {
        "discount_id": "DISC-00",
        "discount_type": "None / Auto",
        "discount_value": 0.0,
        "campaign_name": "No Coupon / Auto Markdown",
    },
    "QUICK10": {
        "discount_id": "DISC-01",
        "discount_type": "Percentage",
        "discount_value": 8.0,
        "campaign_name": "Quick 10 Instant Saver",
    },
    "SAVE15": {
        "discount_id": "DISC-02",
        "discount_type": "Percentage",
        "discount_value": 12.0,
        "campaign_name": "Save 15 Everyday Promo",
    },
    "FESTIVE20": {
        "discount_id": "DISC-03",
        "discount_type": "Percentage",
        "discount_value": 15.0,
        "campaign_name": "Festive 20 Celebration",
    },
    "SUPER25": {
        "discount_id": "DISC-04",
        "discount_type": "Percentage",
        "discount_value": 20.0,
        "campaign_name": "Super 25 Mega Deal",
    },
    "WELCOME50": {
        "discount_id": "DISC-05",
        "discount_type": "Flat/Capped",
        "discount_value": 50.0,
        "campaign_name": "Welcome 50 Acquisition",
    },
}


def build_normalized_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split the flat cleaned dataset into 7 normalized relational tables."""
    df = df.sort_values(["order_date", "order_time", "order_id"]).reset_index(drop=True)

    # 1. Customers (12,265 rows): primary_city = most frequent city, first_order_date = earliest order
    city_counts = (
        df.groupby(["customer_id", "city"], as_index=False)
        .size()
        .sort_values(["customer_id", "size", "city"], ascending=[True, False, True])
        .drop_duplicates(subset=["customer_id"], keep="first")
        .rename(columns={"city": "primary_city"})[["customer_id", "primary_city"]]
    )
    customers_df = (
        df.groupby("customer_id", as_index=False)
        .agg(
            customer_segment=("customer_segment", "first"),
            first_order_date=("order_date", "min"),
        )
        .merge(city_counts, on="customer_id", how="left")
        .sort_values("customer_id")
        .reset_index(drop=True)
    )[["customer_id", "customer_segment", "primary_city", "first_order_date"]]

    # 2. Products (50 rows)
    products_df = (
        df.groupby("product_id", as_index=False)
        .agg(
            product_name=("product_name", "first"),
            brand=("brand", "first"),
            category=("category", "first"),
            sub_category=("sub_category", "first"),
            mrp=("mrp", "first"),
            unit_cost_price=("unit_cost_price", "first"),
            unit_selling_price=("unit_selling_price", "first"),
        )
        .sort_values("product_id")
        .reset_index(drop=True)
    )

    # 3. Discounts (6 rows derived from observed coupon_code values)
    coupon_dates = df.groupby("coupon_code", as_index=False).agg(
        start_date=("order_date", "min"),
        end_date=("order_date", "max"),
    )
    discount_rows = []
    for row in coupon_dates.to_dict("records"):
        code = str(row["coupon_code"])
        meta = COUPON_METADATA.get(
            code,
            {
                "discount_id": f"DISC-{len(discount_rows):02d}",
                "discount_type": "Other",
                "discount_value": 0.0,
                "campaign_name": code,
            },
        )
        discount_rows.append(
            {
                "discount_id": meta["discount_id"],
                "coupon_code": code,
                "discount_type": meta["discount_type"],
                "discount_value": meta["discount_value"],
                "campaign_name": meta["campaign_name"],
                "start_date": row["start_date"],
                "end_date": row["end_date"],
            }
        )
    discounts_df = pd.DataFrame(discount_rows).sort_values("discount_id").reset_index(drop=True)
    coupon_to_id = dict(zip(discounts_df["coupon_code"], discounts_df["discount_id"]))

    # Precompute order/item financials (raw discount_amount is per unit)
    gross_sales = (df["quantity"] * df["unit_selling_price"]).round(2)
    order_discount = (df["quantity"] * df["discount_amount"]).round(2)
    net_merchandise = (gross_sales - order_discount).round(2)
    cost_amount = (df["quantity"] * df["unit_cost_price"]).round(2)
    profit = (net_merchandise - cost_amount).round(2)

    # 4. Orders (50,000 rows)
    orders_df = pd.DataFrame(
        {
            "order_id": df["order_id"],
            "customer_id": df["customer_id"],
            "order_datetime": df["order_datetime"],
            "order_date": df["order_date"],
            "order_time": df["order_time"],
            "city": df["city"],
            "store_id": df["store_id"],
            "discount_id": df["coupon_code"].map(coupon_to_id),
            "coupon_code": df["coupon_code"],
            "order_channel": df["order_channel"],
            "order_status": df["delivery_status"],
            "total_quantity": df["quantity"],
            "gross_amount": gross_sales,
            "discount_amount": order_discount,
            "net_merchandise_sales": net_merchandise,
            "delivery_fee": df["delivery_fee"],
            "surge_fee": df["surge_fee"],
            "packaging_fee": df["packaging_fee"],
            "tax_amount": df["tax_amount"],
            "total_amount": df["total_amount"],
            "customer_rating": df["customer_rating"],
        }
    )

    # 5. OrderItems (50,000 rows)
    order_items_df = pd.DataFrame(
        {
            "order_item_id": [f"ITEM-{i:06d}" for i in range(1, len(df) + 1)],
            "order_id": df["order_id"],
            "product_id": df["product_id"],
            "quantity": df["quantity"],
            "unit_price": df["unit_selling_price"],
            "unit_cost": df["unit_cost_price"],
            "gross_sales": gross_sales,
            "discount_allocated": order_discount,
            "net_sales": net_merchandise,
            "cost_amount": cost_amount,
            "profit": profit,
            "inventory_stock": df["inventory_stock"],
            "wastage_quantity": df["wastage_quantity"],
        }
    )

    # 6. Payments (50,000 rows, 1:1 with orders)
    payments_df = pd.DataFrame(
        {
            "payment_id": [f"PAY-{i:06d}" for i in range(1, len(df) + 1)],
            "order_id": df["order_id"],
            "payment_method": df["payment_method"],
            "payment_status": df["payment_status"],
            "payment_amount": df["total_amount"],
            "transaction_datetime": df["order_datetime"],
        }
    )

    # 7. Deliveries (50,000 rows, 1:1 with orders)
    is_cancelled = df["delivery_status"] == "Cancelled"
    actual_mins = df["actual_delivery_minutes"].where(~is_cancelled, np.nan)
    delay_mins = (df["actual_delivery_minutes"] - df["estimated_delivery_minutes"]).clip(lower=0)
    delay_mins = delay_mins.where(~is_cancelled, np.nan)

    delivery_sla_status = np.where(
        is_cancelled,
        "Cancelled",
        np.where(
            df["actual_delivery_minutes"] > df["estimated_delivery_minutes"],
            "Delayed",
            "On Time",
        ),
    )
    order_hour = pd.to_datetime(df["order_time"], format="%H:%M:%S").dt.hour

    deliveries_df = pd.DataFrame(
        {
            "delivery_id": [f"DEL-{i:06d}" for i in range(1, len(df) + 1)],
            "order_id": df["order_id"],
            "delivery_partner_id": df["delivery_partner_id"],
            "delivery_distance_km": df["delivery_distance_km"],
            "promised_delivery_minutes": df["estimated_delivery_minutes"],
            "delivery_minutes": actual_mins.astype("Int64"),
            "delivery_status": delivery_sla_status,
            "order_hour": order_hour.astype(int),
            "delay_minutes": delay_mins.astype("Int64"),
            "delivery_rating": df["delivery_rating"],
        }
    )

    return {
        "customers": customers_df,
        "products": products_df,
        "discounts": discounts_df,
        "orders": orders_df,
        "order_items": order_items_df,
        "payments": payments_df,
        "deliveries": deliveries_df,
    }


def validate_normalized_tables(tables: dict[str, pd.DataFrame]) -> None:
    """Verify relational keys and exact financial reconciliation across the 7 tables."""
    customers_df = tables["customers"]
    products_df = tables["products"]
    discounts_df = tables["discounts"]
    orders_df = tables["orders"]
    items_df = tables["order_items"]
    payments_df = tables["payments"]
    deliveries_df = tables["deliveries"]

    assert customers_df["customer_id"].is_unique
    assert products_df["product_id"].is_unique
    assert discounts_df["discount_id"].is_unique
    assert orders_df["order_id"].is_unique
    assert items_df["order_item_id"].is_unique
    assert payments_df["payment_id"].is_unique and payments_df["order_id"].is_unique
    assert deliveries_df["delivery_id"].is_unique and deliveries_df["order_id"].is_unique

    assert set(orders_df["customer_id"]).issubset(set(customers_df["customer_id"]))
    assert set(orders_df["discount_id"]).issubset(set(discounts_df["discount_id"]))
    assert set(items_df["order_id"]) == set(orders_df["order_id"])
    assert set(items_df["product_id"]).issubset(set(products_df["product_id"]))
    assert set(payments_df["order_id"]) == set(orders_df["order_id"])
    assert set(deliveries_df["order_id"]) == set(orders_df["order_id"])

    merged_items = orders_df.merge(
        items_df.groupby("order_id", as_index=False)[["gross_sales", "discount_allocated", "net_sales"]].sum(),
        on="order_id",
    )
    assert np.allclose(merged_items["gross_amount"], merged_items["gross_sales"], atol=1e-6)
    assert np.allclose(merged_items["discount_amount"], merged_items["discount_allocated"], atol=1e-6)
    assert np.allclose(merged_items["net_merchandise_sales"], merged_items["net_sales"], atol=1e-6)
    assert np.allclose(orders_df["total_amount"], payments_df["payment_amount"], atol=1e-6)


def main() -> None:
    """Read cleaned staging CSV, build 7 normalized tables, validate, and save to data/processed/."""
    if not CLEANED_INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Cleaned file missing: {CLEANED_INPUT_FILE}. Run python -m python.clean_data first."
        )

    df = pd.read_csv(CLEANED_INPUT_FILE)
    tables = build_normalized_tables(df)
    validate_normalized_tables(tables)

    print("Normalized 7 Tables from Cleaned 50k Dataset -> data/processed/")
    print("-" * 68)
    for name, table_df in tables.items():
        out_path = DATA_PROCESSED_DIR / f"{name}.csv"
        table_df.to_csv(out_path, index=False)
        print(f"  {name:<14} -> {len(table_df):>7,} rows x {table_df.shape[1]:>2} cols | {out_path.name}")
    print("-" * 68)
    print("All relational PK/FK and financial reconciliation checks PASSED.")


if __name__ == "__main__":
    main()
