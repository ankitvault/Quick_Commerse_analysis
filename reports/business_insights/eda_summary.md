# Exploratory Data Analysis (EDA) Summary

## 1. Dataset Overview & Data Quality
- **Source Records**: `50,000` orders (`2026-01-01` to `2026-10-31`)
- **Delivered Orders**: `45,243` (`90.49%`) | **Cancelled Orders**: `4,757` (`9.51%`)
- **Duplicates**: `0` exact duplicates, `0` duplicate `order_id`s
- **Legitimate Nulls**: `customer_rating` (`11,510`), `delivery_rating` (`11,510`), and `delivery_minutes`/`delay_minutes` (`4,757` on Cancelled orders)

## 2. Descriptive Statistics (Delivered Order Items)
```text
       quantity  unit_price  gross_sales  discount_allocated  net_sales  cost_amount    profit
count  45243.00    45243.00     45243.00            45243.00   45243.00     45243.00  45243.00
mean       1.61      103.38       148.27                8.78     139.49       111.23     28.26
std        0.89       92.24       144.85               17.22     136.18       116.27     25.85
min        1.00       16.00        16.00                0.00      12.00         8.00    -27.00
25%        1.00       38.00        58.00                0.00      54.00        40.00     12.00
50%        1.00       66.00       105.00                1.60      96.60        76.00     22.00
75%        2.00      138.00       185.00                9.44     180.00       140.00     37.92
max        5.00      399.00      1197.00              239.40    1197.00       960.00    252.00
```

## 3. Visual Insights (13 Charts in `reports/eda/`)
- **`01_monthly_revenue_orders.png`**: Peak month is October (₹661,291.23 across 4,697 orders); lowest is February (₹588,010.76, 4,192 orders).
- **`02_city_revenue_aov.png`**: Bengaluru leads with ₹1,512,878.09 (10,871 orders), followed by Mumbai & Delhi NCR; Ahmedabad trails at ₹177,870.03.
- **`03_category_revenue_profit.png`**: Dairy, Bread & Eggs leads revenue (₹1,298,826.23), while Fruits & Vegetables achieves the highest margin (34.34%).
- **`04_top_bottom_products_profit.png`**: Top SKU 'Shimla Apple 4 pcs' generated ₹48,680.08 profit, vs. ₹4,256.00 for lowest SKU 'Electral ORS Powder 21.8g'.
- **`05_revenue_order_distribution.png`**: Order net revenue is right-skewed: median ₹96.60, mean ₹139.49, max ₹1,197.00.
- **`06_payment_method_mix.png`**: UPI dominates with 28,045 delivered orders (62.0%) and ₹3,919,137.99 revenue.
- **`07_customer_segment_performance.png`**: New customers yield 15.98% margin vs. 21.74% for Premium, showing heavy acquisition promo compression.
- **`08_repeat_customer_frequency.png`**: 10,993 of 12,143 active customers (90.53%) made 2+ delivered orders.
- **`09_delivery_sla_by_city.png`**: Every city currently averages ~45%–46% On-Time rate (overall 45.61%), indicating systemic promised-ETA tightness across dark stores.
- **`10_hourly_demand_and_delays.png`**: Peak hourly volume occurs at hour 19:00 (4,630 orders; delay rate 59.6%).
- **`11_discount_campaign_impact.png`**: WELCOME50 gave ₹175,100.59 discount at only 7.54% margin, vs. 24.40% margin on NONE (auto/no-coupon) orders.
- **`12_weekday_vs_weekend.png`**: Average daily delivered revenue is ₹905,078.68 on Weekdays vs. ₹892,785.78 on Weekends.
- **`13_correlation_heatmap.png`**: delay_minutes vs. delivery_rating correlation = -0.735; discount_amount vs. profit correlation = -0.046.
