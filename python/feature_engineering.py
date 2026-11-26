"""Extract and export SQL-engineered analytical features from QuickCommerceDB.

Reads the four SQL analytical views created by sql/03_create_views.sql:
    - dbo.vw_FactOrders       (order-level timing, SLA, basket size, discount %)
    - dbo.vw_FactOrderItems   (item-level revenue, cost, profit, profit margin %)
    - dbo.vw_CustomerFeatures (customer lifetime orders, repeat indicator, RFM)
    - dbo.vw_ProductFeatures  (SKU realized margin, units sold, wastage)

Exports clean feature datasets and a KPI summary benchmark to data/exports/.
"""

from __future__ import annotations

import pandas as pd

from python.config import DATA_EXPORTS_DIR, get_sqlalchemy_engine


def fetch_sql_view(view_name: str) -> pd.DataFrame:
    """Read an analytical SQL Server view into a Pandas DataFrame."""
    engine = get_sqlalchemy_engine(database="QuickCommerceDB")
    with engine.connect() as conn:
        return pd.read_sql(f"SELECT * FROM dbo.{view_name}", conn)


def build_kpi_summary(
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    cust_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute canonical business KPIs from SQL-extracted feature views."""
    delivered_orders = orders_df[orders_df["order_status"] == "Delivered"]
    delivered_items = items_df[items_df["order_status"] == "Delivered"]

    total_revenue = round(float(delivered_items["net_sales"].sum()), 2)
    total_cost = round(float(delivered_items["cost_amount"].sum()), 2)
    total_profit = round(float(delivered_items["profit"].sum()), 2)
    total_gross = round(float(delivered_items["gross_sales"].sum()), 2)
    total_discount = round(float(delivered_items["discount_allocated"].sum()), 2)

    n_total_orders = int(orders_df["order_id"].nunique())
    n_delivered = int(delivered_orders["order_id"].nunique())
    n_cancelled = int((orders_df["order_status"] == "Cancelled").sum())
    n_returned = int((orders_df["order_status"] == "Returned").sum())

    n_customers = int(cust_df["customer_id"].nunique())
    n_active_cust = int((cust_df["delivered_orders"] >= 1).sum())
    n_repeat_cust = int((cust_df["is_repeat_delivered_customer"] == 1).sum())
    n_new_seg = int((cust_df["customer_segment"] == "New").sum())

    n_discounted = int((delivered_orders["discount_amount"] > 0).sum())
    n_ontime = int((delivered_orders["delivery_status"] == "On Time").sum())
    n_delayed = int((delivered_orders["delivery_status"] == "Delayed").sum())

    metrics = [
        ("Total Revenue", total_revenue),
        ("Total Orders", n_total_orders),
        ("Delivered Orders", n_delivered),
        ("Cancelled Orders", n_cancelled),
        ("Returned Orders", n_returned),
        ("Total Customers", n_customers),
        ("Active Delivered Customers", n_active_cust),
        ("Repeat Customers", n_repeat_cust),
        ("Repeat Customer Rate %", round(n_repeat_cust * 100.0 / n_active_cust, 2)),
        ("New Segment Customers", n_new_seg),
        ("Average Order Value", round(total_revenue / n_delivered, 2)),
        ("Total Quantity Sold", int(delivered_items["quantity"].sum())),
        ("Total Profit", total_profit),
        ("Total Cost", total_cost),
        ("Profit Margin %", round(total_profit * 100.0 / total_revenue, 2)),
        ("Average Profit per Order", round(total_profit / n_delivered, 2)),
        ("Total Discount", total_discount),
        ("Discount Percentage %", round(total_discount * 100.0 / total_gross, 2)),
        ("Discounted Delivered Orders", n_discounted),
        ("Average Discount per Discounted Order", round(total_discount / n_discounted, 2)),
        ("Average Delivery Time (min)", round(float(delivered_orders["delivery_minutes"].mean()), 2)),
        ("On-Time Orders", n_ontime),
        ("Delayed Orders", n_delayed),
        ("On-Time Delivery Rate %", round(n_ontime * 100.0 / n_delivered, 2)),
        ("Average Delay Minutes", round(float(delivered_orders["delay_minutes"].mean()), 2)),
        ("Average Orders per Active Customer", round(n_delivered / n_active_cust, 2)),
        ("Revenue per Active Customer", round(total_revenue / n_active_cust, 2)),
    ]
    return pd.DataFrame(metrics, columns=["metric_name", "metric_value"])


def main() -> None:
    """Extract SQL views, engineer/verify summary features, and save to data/exports/."""
    DATA_EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

    orders_df = fetch_sql_view("vw_FactOrders")
    items_df = fetch_sql_view("vw_FactOrderItems")
    cust_df = fetch_sql_view("vw_CustomerFeatures")
    prod_df = fetch_sql_view("vw_ProductFeatures")

    # Add weekend label & repeat flag on order_features for convenient downstream EDA
    orders_df["day_type"] = orders_df["is_weekend"].map({1: "Weekend", 0: "Weekday"})
    cust_repeat_map = cust_df.set_index("customer_id")["is_repeat_delivered_customer"].to_dict()
    orders_df["is_repeat_customer"] = orders_df["customer_id"].map(cust_repeat_map).fillna(0).astype(int)

    kpi_df = build_kpi_summary(orders_df, items_df, cust_df)

    outputs = {
        "order_features.csv": orders_df,
        "item_features.csv": items_df,
        "customer_features.csv": cust_df,
        "product_features.csv": prod_df,
        "sql_kpi_summary.csv": kpi_df,
    }

    print("SQL-Extracted Feature Datasets Exported -> data/exports/")
    print("-" * 65)
    for fname, df in outputs.items():
        out_path = DATA_EXPORTS_DIR / fname
        df.to_csv(out_path, index=False)
        print(f"  {fname:<24} -> {len(df):>7,} rows x {df.shape[1]:>2} cols")
    print("-" * 65)
    print("\nCanonical KPI Benchmark Summary:")
    print(kpi_df.to_string(index=False))


if __name__ == "__main__":
    main()
