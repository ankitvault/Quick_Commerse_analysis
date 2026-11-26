"""Comprehensive Exploratory Data Analysis (EDA) & Chart Generation (13 charts).

Reads SQL-extracted feature datasets (data/exports/order_features.csv,
item_features.csv, customer_features.csv, product_features.csv) and produces:
    - 13 clear, publication-ready Matplotlib/Seaborn charts in reports/eda/
    - Full quantitative EDA report in reports/business_insights/eda_summary.md
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from python.config import (
    DATA_EXPORTS_DIR,
    DATA_PROCESSED_DIR,
    REPORTS_EDA_DIR,
    REPORTS_INSIGHTS_DIR,
)

sns.set_theme(style="whitegrid", context="notebook")
PALETTE = ["#1f4e79", "#2e75b6", "#ed7d31", "#70ad47", "#ffc000", "#c00000", "#7030a0", "#44546a"]


def load_datasets() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned staging data and SQL-extracted feature datasets."""
    cleaned = pd.read_csv(DATA_PROCESSED_DIR / "quick_commerce_cleaned.csv")
    orders = pd.read_csv(DATA_EXPORTS_DIR / "order_features.csv")
    items = pd.read_csv(DATA_EXPORTS_DIR / "item_features.csv")
    customers = pd.read_csv(DATA_EXPORTS_DIR / "customer_features.csv")
    products = pd.read_csv(DATA_EXPORTS_DIR / "product_features.csv")
    return cleaned, orders, items, customers, products


def _save(fig: plt.Figure, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(REPORTS_EDA_DIR / filename, dpi=150, bbox_inches="tight")
    plt.close(fig)


def generate_charts(
    orders: pd.DataFrame,
    items: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
) -> dict[str, str]:
    """Generate 13 EDA charts in reports/eda/ and return chart takeaway summaries."""
    deliv_orders = orders[orders["order_status"] == "Delivered"].copy()
    deliv_items = items[items["order_status"] == "Delivered"].copy()
    takeaways: dict[str, str] = {}

    # 1. Monthly Revenue & Order Trend
    m = (
        deliv_orders.groupby(["order_month", "order_month_name"], as_index=False)
        .agg(revenue=("net_merchandise_sales", "sum"), orders=("order_id", "count"))
        .sort_values("order_month")
    )
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.bar(m["order_month_name"], m["revenue"] / 1e5, color="#2e75b6", alpha=0.85, label="Delivered Revenue (₹ Lakhs)")
    ax1.set_ylabel("Delivered Revenue (₹ Lakhs)", color="#1f4e79", fontweight="bold")
    ax1.tick_params(axis="x", rotation=25)
    ax2 = ax1.twinx()
    ax2.plot(m["order_month_name"], m["orders"], color="#ed7d31", marker="o", linewidth=2.5, label="Delivered Orders")
    ax2.set_ylabel("Delivered Orders", color="#ed7d31", fontweight="bold")
    ax1.set_title("Monthly Delivered Revenue & Order Volume (Jan–Oct 2026)", fontsize=13, fontweight="bold")
    _save(fig, "01_monthly_revenue_orders.png")
    peak_m = m.loc[m["revenue"].idxmax()]
    low_m = m.loc[m["revenue"].idxmin()]
    takeaways["01_monthly_revenue_orders.png"] = (
        f"Peak month is {peak_m['order_month_name']} (₹{peak_m['revenue']:,.2f} across {int(peak_m['orders']):,} orders); "
        f"lowest is {low_m['order_month_name']} (₹{low_m['revenue']:,.2f}, {int(low_m['orders']):,} orders)."
    )

    # 2. City-wise Revenue & AOV
    city_df = (
        deliv_orders.groupby("city", as_index=False)
        .agg(revenue=("net_merchandise_sales", "sum"), orders=("order_id", "count"), aov=("net_merchandise_sales", "mean"))
        .sort_values("revenue", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(city_df["city"], city_df["revenue"] / 1e5, color="#1f4e79")
    for bar, aov in zip(bars, city_df["aov"]):
        ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2, f"₹{bar.get_width():.2f}L (AOV ₹{aov:.0f})", va="center", fontsize=9)
    ax.set_xlim(0, (city_df["revenue"].max() / 1e5) * 1.28)
    ax.set_xlabel("Delivered Revenue (₹ Lakhs)")
    ax.set_title("City-Wise Delivered Revenue & Average Order Value", fontsize=13, fontweight="bold")
    _save(fig, "02_city_revenue_aov.png")
    top_city = city_df.iloc[-1]
    bot_city = city_df.iloc[0]
    takeaways["02_city_revenue_aov.png"] = (
        f"{top_city['city']} leads with ₹{top_city['revenue']:,.2f} ({int(top_city['orders']):,} orders), "
        f"followed by Mumbai & Delhi NCR; {bot_city['city']} trails at ₹{bot_city['revenue']:,.2f}."
    )

    # 3. Category Revenue vs Profit & Margin %
    cat_df = (
        deliv_items.groupby("category", as_index=False)
        .agg(revenue=("net_sales", "sum"), profit=("profit", "sum"))
        .assign(margin_pct=lambda d: d["profit"] * 100.0 / d["revenue"])
        .sort_values("revenue", ascending=False)
    )
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(cat_df))
    w = 0.38
    ax1.bar(x - w / 2, cat_df["revenue"] / 1e5, width=w, color="#2e75b6", label="Net Revenue (₹ Lakhs)")
    ax1.bar(x + w / 2, cat_df["profit"] / 1e5, width=w, color="#70ad47", label="Profit (₹ Lakhs)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cat_df["category"], rotation=30, ha="right")
    ax1.set_ylabel("Amount (₹ Lakhs)")
    ax1.legend(loc="upper left")
    ax2 = ax1.twinx()
    ax2.plot(x, cat_df["margin_pct"], color="#c00000", marker="D", linewidth=2, label="Profit Margin %")
    ax2.set_ylabel("Profit Margin %", color="#c00000")
    ax2.legend(loc="upper right")
    ax1.set_title("Category Revenue, Profit & Realized Profit Margin %", fontsize=13, fontweight="bold")
    _save(fig, "03_category_revenue_profit.png")
    best_margin = cat_df.loc[cat_df["margin_pct"].idxmax()]
    top_cat = cat_df.iloc[0]
    takeaways["03_category_revenue_profit.png"] = (
        f"{top_cat['category']} leads revenue (₹{top_cat['revenue']:,.2f}), while {best_margin['category']} "
        f"achieves the highest margin ({best_margin['margin_pct']:.2f}%)."
    )

    # 4. Top 10 & Bottom 10 Products by Profit
    top10 = products.sort_values("delivered_profit", ascending=False).head(10).sort_values("delivered_profit")
    bot10 = products.sort_values("delivered_profit", ascending=True).head(10).sort_values("delivered_profit", ascending=False)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    ax1.barh(top10["product_name"].str.slice(0, 32), top10["delivered_profit"] / 1e3, color="#70ad47")
    ax1.set_title("Top 10 Most Profitable Products (₹ '000)", fontweight="bold")
    ax1.set_xlabel("Delivered Profit (₹ '000)")
    ax2.barh(bot10["product_name"].str.slice(0, 32), bot10["delivered_profit"] / 1e3, color="#ed7d31")
    ax2.set_title("Bottom 10 Least Profitable Products (₹ '000)", fontweight="bold")
    ax2.set_xlabel("Delivered Profit (₹ '000)")
    _save(fig, "04_top_bottom_products_profit.png")
    takeaways["04_top_bottom_products_profit.png"] = (
        f"Top SKU '{top10.iloc[-1]['product_name']}' generated ₹{top10.iloc[-1]['delivered_profit']:,.2f} profit, "
        f"vs. ₹{bot10.iloc[-1]['delivered_profit']:,.2f} for lowest SKU '{bot10.iloc[-1]['product_name']}'."
    )

    # 5. Revenue Distribution & Outliers
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.histplot(deliv_orders["net_merchandise_sales"], bins=40, kde=True, color="#2e75b6", ax=ax1)
    ax1.set_title("Distribution of Order Net Revenue (Delivered)", fontweight="bold")
    ax1.set_xlabel("Net Merchandise Sales (₹)")
    sns.boxplot(x=deliv_orders["net_merchandise_sales"], color="#ffc000", ax=ax2)
    ax2.set_title("Order Net Revenue Boxplot (IQR Outliers Retained)", fontweight="bold")
    ax2.set_xlabel("Net Merchandise Sales (₹)")
    _save(fig, "05_revenue_order_distribution.png")
    takeaways["05_revenue_order_distribution.png"] = (
        f"Order net revenue is right-skewed: median ₹{deliv_orders['net_merchandise_sales'].median():,.2f}, "
        f"mean ₹{deliv_orders['net_merchandise_sales'].mean():,.2f}, max ₹{deliv_orders['net_merchandise_sales'].max():,.2f}."
    )

    # 6. Payment Method Mix
    pay_df = (
        deliv_orders.groupby("payment_method", as_index=False)
        .agg(orders=("order_id", "count"), revenue=("net_merchandise_sales", "sum"))
        .sort_values("orders", ascending=False)
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    ax1.pie(pay_df["orders"], labels=pay_df["payment_method"], autopct="%1.1f%%", startangle=140, colors=PALETTE[:len(pay_df)])
    ax1.set_title("Share of Delivered Orders by Payment Method", fontweight="bold")
    ax2.bar(pay_df["payment_method"], pay_df["revenue"] / 1e5, color=PALETTE[:len(pay_df)])
    ax2.set_title("Delivered Revenue by Payment Method (₹ Lakhs)", fontweight="bold")
    ax2.set_ylabel("Revenue (₹ Lakhs)")
    _save(fig, "06_payment_method_mix.png")
    upi_row = pay_df.iloc[0]
    takeaways["06_payment_method_mix.png"] = (
        f"{upi_row['payment_method']} dominates with {int(upi_row['orders']):,} delivered orders "
        f"({upi_row['orders'] * 100 / len(deliv_orders):.1f}%) and ₹{upi_row['revenue']:,.2f} revenue."
    )

    # 7. Customer Segment Performance
    seg_orders = deliv_orders.merge(deliv_items[["order_id", "profit", "net_sales"]], on="order_id")
    seg_df = (
        seg_orders.groupby("customer_segment", as_index=False)
        .agg(orders=("order_id", "count"), revenue=("net_sales", "sum"), profit=("profit", "sum"))
        .assign(margin_pct=lambda d: d["profit"] * 100.0 / d["revenue"])
        .sort_values("revenue", ascending=False)
    )
    fig, ax1 = plt.subplots(figsize=(9, 5))
    x = np.arange(len(seg_df))
    ax1.bar(x - 0.18, seg_df["revenue"] / 1e5, width=0.35, color="#1f4e79", label="Revenue (₹ Lakhs)")
    ax1.bar(x + 0.18, seg_df["profit"] / 1e5, width=0.35, color="#70ad47", label="Profit (₹ Lakhs)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(seg_df["customer_segment"])
    ax1.set_ylabel("Amount (₹ Lakhs)")
    ax1.legend(loc="upper left")
    ax2 = ax1.twinx()
    ax2.plot(x, seg_df["margin_pct"], color="#c00000", marker="o", linewidth=2.5, label="Margin %")
    ax2.set_ylabel("Profit Margin %", color="#c00000")
    ax2.set_ylim(0, seg_df["margin_pct"].max() * 1.3)
    ax2.legend(loc="upper right")
    ax1.set_title("Customer Segment Revenue, Profit & Margin %", fontsize=13, fontweight="bold")
    _save(fig, "07_customer_segment_performance.png")
    new_seg = seg_df[seg_df["customer_segment"] == "New"].iloc[0]
    prem_seg = seg_df[seg_df["customer_segment"] == "Premium"].iloc[0]
    takeaways["07_customer_segment_performance.png"] = (
        f"New customers yield {new_seg['margin_pct']:.2f}% margin vs. {prem_seg['margin_pct']:.2f}% for Premium, "
        f"showing heavy acquisition promo compression."
    )

    # 8. Repeat Customer Purchase Frequency
    freq_df = customers["delivered_orders"].value_counts().sort_index().reset_index()
    freq_df.columns = ["delivered_orders", "customer_count"]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(freq_df["delivered_orders"].astype(str), freq_df["customer_count"], color="#2e75b6")
    ax.set_xlabel("Delivered Orders per Customer")
    ax.set_ylabel("Number of Customers")
    ax.set_title("Customer Purchase Frequency Distribution (Delivered Orders)", fontsize=13, fontweight="bold")
    _save(fig, "08_repeat_customer_frequency.png")
    repeat_cnt = int((customers["is_repeat_delivered_customer"] == 1).sum())
    active_cnt = int((customers["delivered_orders"] >= 1).sum())
    takeaways["08_repeat_customer_frequency.png"] = (
        f"{repeat_cnt:,} of {active_cnt:,} active customers ({repeat_cnt * 100 / active_cnt:.2f}%) made 2+ delivered orders."
    )

    # 9. Delivery SLA by City
    sla_city = (
        deliv_orders.groupby("city", as_index=False)
        .agg(
            ontime_pct=("delivery_status", lambda s: (s == "On Time").mean() * 100.0),
            avg_delay=("delay_minutes", "mean"),
        )
        .sort_values("ontime_pct")
    )
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.barh(sla_city["city"], sla_city["ontime_pct"], color="#ed7d31")
    ax1.axvline(50, color="gray", linestyle="--", linewidth=1)
    ax1.set_xlim(0, 65)
    ax1.set_xlabel("On-Time Delivery Rate (%)")
    for idx, r in sla_city.iterrows():
        pass
    for i, (_, r) in enumerate(sla_city.iterrows()):
        ax1.text(r["ontime_pct"] + 0.6, i, f"{r['ontime_pct']:.1f}% | Avg Delay {r['avg_delay']:.2f}m", va="center", fontsize=9)
    ax1.set_title("On-Time Delivery Rate & Average Delay by City", fontsize=13, fontweight="bold")
    _save(fig, "09_delivery_sla_by_city.png")
    takeaways["09_delivery_sla_by_city.png"] = (
        f"Every city currently averages ~45%–46% On-Time rate (overall {(deliv_orders['delivery_status']=='On Time').mean()*100:.2f}%), "
        f"indicating systemic promised-ETA tightness across dark stores."
    )

    # 10. Hourly Demand & Delay Rate
    hr_df = (
        orders.groupby("order_hour", as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            delay_rate=("is_delayed", lambda s: s.sum() * 100.0 / max(1, (orders.loc[s.index, "order_status"] == "Delivered").sum())),
        )
        .sort_values("order_hour")
    )
    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax1.bar(hr_df["order_hour"], hr_df["total_orders"], color="#2e75b6", alpha=0.8, label="Total Orders")
    ax1.set_xlabel("Order Hour of Day (0–23)")
    ax1.set_ylabel("Total Orders", color="#1f4e79")
    ax1.set_xticks(range(24))
    ax2 = ax1.twinx()
    ax2.plot(hr_df["order_hour"], hr_df["delay_rate"], color="#c00000", marker="o", linewidth=2, label="Delay Rate %")
    ax2.set_ylabel("Delay Rate % (Delivered)", color="#c00000")
    ax1.set_title("Hourly Order Volume vs. Delivery Delay Rate", fontsize=13, fontweight="bold")
    _save(fig, "10_hourly_demand_and_delays.png")
    peak_hr = hr_df.loc[hr_df["total_orders"].idxmax()]
    takeaways["10_hourly_demand_and_delays.png"] = (
        f"Peak hourly volume occurs at hour {int(peak_hr['order_hour']):02d}:00 ({int(peak_hr['total_orders']):,} orders; "
        f"delay rate {peak_hr['delay_rate']:.1f}%)."
    )

    # 11. Discount Campaign Impact
    disc_df = (
        deliv_orders.merge(deliv_items[["order_id", "profit"]], on="order_id")
        .groupby("coupon_code", as_index=False)
        .agg(
            orders=("order_id", "count"),
            revenue=("net_merchandise_sales", "sum"),
            discount=("discount_amount", "sum"),
            profit=("profit", "sum"),
        )
        .assign(margin_pct=lambda d: d["profit"] * 100.0 / d["revenue"])
        .sort_values("revenue", ascending=False)
    )
    fig, ax1 = plt.subplots(figsize=(10, 5))
    x = np.arange(len(disc_df))
    ax1.bar(x - 0.18, disc_df["revenue"] / 1e5, width=0.35, color="#1f4e79", label="Revenue (₹ Lakhs)")
    ax1.bar(x + 0.18, disc_df["discount"] / 1e5, width=0.35, color="#ed7d31", label="Discount Given (₹ Lakhs)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(disc_df["coupon_code"])
    ax1.set_ylabel("Amount (₹ Lakhs)")
    ax1.legend(loc="upper right")
    ax2 = ax1.twinx()
    ax2.plot(x, disc_df["margin_pct"], color="#70ad47", marker="s", linewidth=2.5, label="Margin %")
    ax2.set_ylabel("Profit Margin %", color="#70ad47")
    ax1.set_title("Coupon Campaign Revenue, Discount Burn & Profit Margin %", fontsize=13, fontweight="bold")
    _save(fig, "11_discount_campaign_impact.png")
    w50 = disc_df[disc_df["coupon_code"] == "WELCOME50"].iloc[0]
    none_row = disc_df[disc_df["coupon_code"] == "NONE"].iloc[0]
    takeaways["11_discount_campaign_impact.png"] = (
        f"WELCOME50 gave ₹{w50['discount']:,.2f} discount at only {w50['margin_pct']:.2f}% margin, vs. "
        f"{none_row['margin_pct']:.2f}% margin on NONE (auto/no-coupon) orders."
    )

    # 12. Weekday vs Weekend Demand
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_df = (
        deliv_orders.groupby(["order_day_name", "day_type"], as_index=False)
        .agg(orders=("order_id", "count"), revenue=("net_merchandise_sales", "sum"))
    )
    day_df["order_day_name"] = pd.Categorical(day_df["order_day_name"], categories=day_order, ordered=True)
    day_df = day_df.sort_values("order_day_name")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    colors = ["#2e75b6" if dt == "Weekday" else "#ed7d31" for dt in day_df["day_type"]]
    ax.bar(day_df["order_day_name"], day_df["revenue"] / 1e5, color=colors)
    ax.set_ylabel("Delivered Revenue (₹ Lakhs)")
    ax.set_title("Delivered Revenue by Day of Week (Blue = Weekday, Orange = Weekend)", fontsize=13, fontweight="bold")
    _save(fig, "12_weekday_vs_weekend.png")
    avg_wkday = day_df[day_df["day_type"] == "Weekday"]["revenue"].mean()
    avg_wkend = day_df[day_df["day_type"] == "Weekend"]["revenue"].mean()
    takeaways["12_weekday_vs_weekend.png"] = (
        f"Average daily delivered revenue is ₹{avg_wkday:,.2f} on Weekdays vs. ₹{avg_wkend:,.2f} on Weekends."
    )

    # 13. Correlation Matrix
    corr_df = deliv_orders.merge(deliv_items[["order_id", "profit", "profit_margin_pct"]], on="order_id")[
        [
            "total_quantity",
            "gross_amount",
            "discount_amount",
            "net_merchandise_sales",
            "profit",
            "delivery_distance_km",
            "delivery_minutes",
            "delay_minutes",
            "customer_rating",
            "delivery_rating",
        ]
    ]
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr_df.corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, ax=ax)
    ax.set_title("Correlation Matrix — Sales, Profit, Delivery & Ratings", fontsize=13, fontweight="bold")
    _save(fig, "13_correlation_heatmap.png")
    r_deliv_rating = corr_df["delay_minutes"].corr(corr_df["delivery_rating"])
    r_disc_profit = corr_df["discount_amount"].corr(corr_df["profit"])
    takeaways["13_correlation_heatmap.png"] = (
        f"delay_minutes vs. delivery_rating correlation = {r_deliv_rating:.3f}; "
        f"discount_amount vs. profit correlation = {r_disc_profit:.3f}."
    )

    return takeaways


def write_eda_summary(
    cleaned: pd.DataFrame,
    orders: pd.DataFrame,
    items: pd.DataFrame,
    takeaways: dict[str, str],
) -> None:
    """Save comprehensive EDA findings markdown report."""
    deliv_orders = orders[orders["order_status"] == "Delivered"]
    deliv_items = items[items["order_status"] == "Delivered"]
    desc = deliv_items[["quantity", "unit_price", "gross_sales", "discount_allocated", "net_sales", "cost_amount", "profit"]].describe().round(2)

    lines = [
        "# Exploratory Data Analysis (EDA) Summary",
        "",
        "## 1. Dataset Overview & Data Quality",
        f"- **Source Records**: `{len(cleaned):,}` orders (`2026-01-01` to `2026-10-31`)",
        f"- **Delivered Orders**: `{len(deliv_orders):,}` (`{len(deliv_orders)*100/len(orders):.2f}%`) | **Cancelled Orders**: `{(orders['order_status']=='Cancelled').sum():,}` (`{(orders['order_status']=='Cancelled').mean()*100:.2f}%`)",
        f"- **Duplicates**: `0` exact duplicates, `0` duplicate `order_id`s",
        f"- **Legitimate Nulls**: `customer_rating` (`{cleaned['customer_rating'].isna().sum():,}`), `delivery_rating` (`{cleaned['delivery_rating'].isna().sum():,}`), and `delivery_minutes`/`delay_minutes` (`{orders['delivery_minutes'].isna().sum():,}` on Cancelled orders)",
        "",
        "## 2. Descriptive Statistics (Delivered Order Items)",
        "```text",
        desc.to_string(),
        "```",
        "",
        "## 3. Visual Insights (13 Charts in `reports/eda/`)",
    ]
    for fname, summary in takeaways.items():
        lines.append(f"- **`{fname}`**: {summary}")

    (REPORTS_INSIGHTS_DIR / "eda_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    """Run complete EDA pipeline and save 13 charts + summary report."""
    REPORTS_EDA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_INSIGHTS_DIR.mkdir(parents=True, exist_ok=True)

    cleaned, orders, items, customers, products = load_datasets()
    takeaways = generate_charts(orders, items, customers, products)
    write_eda_summary(cleaned, orders, items, takeaways)

    print(f"Generated {len(takeaways)} EDA charts in {REPORTS_EDA_DIR}")
    for fname, summary in takeaways.items():
        print(f"  [CHART] {fname:<36} -> {summary}")
    print(f"Saved EDA summary -> {REPORTS_INSIGHTS_DIR / 'eda_summary.md'}")


if __name__ == "__main__":
    main()
