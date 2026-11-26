# Quick Commerce Business Analytics — Sales, Profitability, Customer Behaviour & Delivery Performance

> **Synthetic Data Disclaimer**: All records in this project are 100% synthetic (derived from `data/raw/quick_commerce_analytics_50000_rows.csv`, simulating 50,000 orders from Jan–Oct 2026) for analytics portfolio demonstration. They do **not** contain real Zepto, Blinkit, or any company's actual customer transactions.

---

## 1. Project Overview & Business Problem
Quick-commerce platforms promise 10–20 minute grocery and essentials delivery across dense urban dark stores. Rapid order growth often hides **margin erosion from heavy discounting**, **low-margin staple mix**, **order cancellations**, and **peak-hour delivery SLA failures**. This end-to-end analytics project transforms 50,000 raw quick-commerce transactions into a normalized SQL Server warehouse, Python EDA, a Star Schema Power BI report, and five quantified business recommendations.

## 2. Project Objectives
Analyze and improve:
1. Revenue performance (monthly trajectory, city concentration, AOV)
2. Product & category profitability (high-volume vs. high-margin SKUs)
3. Customer purchasing behaviour & segment profitability (`New`, `Regular`, `Premium`)
4. Customer retention, repeat purchase rate, and inter-order cadence
5. Discount campaign effectiveness & promo dependency
6. Payment preferences (`UPI`, `Card`, `Wallet`, `COD`) and failures
7. Delivery SLA performance, delay hotspots, and rating impact
8. City-wise & dark-store operational bottlenecks

## 3. Technology Stack
- **Python 3.15.2**: `pandas`, `numpy`, `matplotlib`, `seaborn`, `Faker`, `SQLAlchemy`, `pyodbc`, `python-dotenv`, `jupyter`, `pytest`
- **Database**: Microsoft SQL Server 2025 (`QuickCommerceDB`), SSMS 22, T-SQL (PKs, FKs, Unique/Check constraints, Indexes, Views, CTEs, Window Functions)
- **BI**: Microsoft Power BI Desktop (`2.160.1151.0`), Import Mode, Power Query M, Star Schema, DAX (`_Measures`), `.pbip` Project

## 4. Architecture Diagram

```mermaid
flowchart LR
    A["Raw 50k CSV"] --> B["Python Cleaning & 7-Table Normalization"]
    B --> C["SQL Server QuickCommerceDB (7 Tables)"]
    C --> D["SQL Feature Views (4 Views)"]
    D --> E["Python Feature Exports & 13 EDA Charts"]
    D --> F["Power BI Import Mode Star Schema (31 DAX Measures, 5 Pages)"]
    C --> G["Automated Validation & Pytest (30 Checks)"]
```

*(See [architecture.md](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/docs/architecture.md) for full details.)*

## 5. Folder Structure
```text
Quick_commerse_practice/
├── data/
│   ├── raw/                  # quick_commerce_analytics_50000_rows.csv (untouched source)
│   ├── processed/            # quick_commerce_cleaned.csv + 7 normalized CSVs
│   └── exports/              # SQL-extracted feature CSVs & reconciliation_report.csv
├── notebooks/
│   └── exploratory_analysis.ipynb
├── python/
│   ├── __init__.py
│   ├── config.py             # Paths, constants, .env SQL connection factory
│   ├── clean_data.py         # Data quality audit, formula check & IQR inspection
│   ├── normalize_tables.py   # Splits cleaned 50k data into 7 relational CSVs
│   ├── load_sql.py           # Idempotent pyodbc batch loader with --reset guard
│   ├── feature_engineering.py# Extracts SQL views & exports KPI benchmarks
│   ├── analysis.py           # Generates 13 EDA charts + eda_summary.md
│   └── validate_data.py      # 30 automated CSV & SQL reconciliation checks
├── sql/
│   ├── 01_create_database.sql
│   ├── 02_create_tables.sql
│   ├── 03_create_views.sql
│   ├── 04_business_queries.sql
│   ├── 05_validation_queries.sql
│   └── 06_advanced_analytics.sql
├── powerbi/
│   ├── Quick_Commerce_Analytics.pbip
│   ├── Quick_Commerce_Analytics.SemanticModel/
│   ├── Quick_Commerce_Analytics.Report/
│   ├── data_model.md
│   ├── dax_measures.md
│   └── power_query.md
├── reports/
│   ├── eda/                  # 13 PNG visualizations
│   ├── screenshots/          # Power BI dashboard screenshots (after Desktop refresh)
│   ├── business_insights/    # data_quality_report.txt, eda_summary.md
│   └── final_report.md       # 5 evidence-based business recommendations
├── docs/
│   ├── architecture.md
│   ├── database_schema.md
│   ├── data_dictionary.md
│   ├── implementation_guide.md
│   └── interview_questions.md
├── tests/
│   ├── test_data_generation.py
│   ├── test_data_quality.py
│   └── test_business_metrics.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. Dataset & Database Schema
- **Source**: `50,000` orders (`2026-01-01` to `2026-10-31`) across `8` cities, `240` dark stores, `50` SKUs (`10` categories), `12,265` customers, and `6` coupon codes.
- **7 Normalized Tables in `QuickCommerceDB`**: `customers` (`12,265`), `products` (`50`), `discounts` (`6`), `orders` (`50,000`), `order_items` (`50,000`), `payments` (`50,000`), `deliveries` (`50,000`).
- **4 SQL Views**: `vw_FactOrders`, `vw_FactOrderItems`, `vw_CustomerFeatures`, `vw_ProductFeatures`.
- *(See [database_schema.md](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/docs/database_schema.md) and [data_dictionary.md](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/docs/data_dictionary.md).)*

## 7. Key KPI Definitions & Verified Results
- **Canonical Revenue Policy**: Net merchandise sales after allocated discounts on `Delivered` orders only, excluding delivery/surge/packaging fees and taxes.

| KPI | Verified Value (SQL & Python) |
|---|---:|
| Total Orders | `50,000` |
| Delivered Orders / Cancelled Orders | `45,243` / `4,757` (`9.51%`) |
| Delivered Net Revenue | `₹6,310,964.95` |
| Delivered Total Cost | `₹5,032,453.00` |
| Delivered Profit | `₹1,278,511.95` (`20.26%` Margin) |
| Average Order Value (Net) | `₹139.49` (`₹179.43` billed) |
| Total Discount (Delivered) | `₹397,081.05` (`5.92%` of Gross) |
| On-Time Delivery Rate | `45.61%` (`15.80` min avg actual vs `14.85` min promised) |
| Repeat Customer Rate | `90.53%` (`10,993` of `12,143` active delivered) |

## 8. Power BI Dashboards (5 Report Pages)
Configured in [Quick_Commerce_Analytics.pbip](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/powerbi/Quick_Commerce_Analytics.pbip) using Import Mode (`Sql.Database("localhost", "QuickCommerceDB")`), dual-fact Star Schema (`DimCustomers`, `DimProducts`, `DimDiscounts`, `DimDate`, `DimCity`, `FactOrders`, `FactOrderItems`), and 31 basic DAX measures:
1. **Executive Overview** — Revenue, Delivered Orders, AOV, Profit, Margin %, Monthly Trend, City & Category splits, Order Status, Revenue vs Profit.
2. **Product Analytics** — Top/Bottom SKUs, Category Revenue vs Profit, Category Margin %, Units Sold.
3. **Customer Analytics** — Total/Repeat/New Customers, Repeat Rate %, Segment Profitability, Orders by City, Top Customers.
4. **Delivery Operations** — Avg Delivery Time, On-Time Rate %, Delayed Orders, Avg Delay, City SLA, Hourly Demand vs Delay Rate.
5. **Discount & Payment Analytics** — Total Discount, Discount %, Discounted Orders, Campaign Revenue vs Profit, Payment Method mix, Discount vs Profit.

## 9. Top Business Insights & Recommendations
1. **Curb Promo Margin Bleed**: `WELCOME50` (`7.54%` margin) and `FESTIVE20` (`7.79%`) erode profit compared to `NONE` (`24.40%`). Enforce first-order-only eligibility and higher MOV (`₹249+`).
2. **Fix Peak-Hour SLA Delays**: `54.39%` of deliveries miss ETA (`59.6%` at `19:00`; hotspots `DS-MUM-42` at `63.77%`), cutting delivery ratings from `4.73★` to `3.69★` (`r = -0.735`). Add peak rider staging & +2 min dynamic ETA buffers.
3. **Cross-Sell High-Margin Fresh with Low-Margin Staples**: Pair `Atta, Rice & Dal` (`9.59%–13.28%` SKU margins) with `Fruits & Vegetables` (`34.34%` category margin) and exclude thin-margin staples from steep promos.
4. **Expand Tier-2 Reach**: `66.28%` of revenue sits in Bengaluru/Mumbai/Delhi NCR, yet Ahmedabad (`₹177.9K`) maintains identical `~₹139` AOV.
5. **Compress 56-Day Reorder Cadence & Recover Failed UPI**: Target 7–14 day replenishment nudges and instant UPI-retry flows (`1,550` failed UPI attempts).

*(Full evidence-backed report in [final_report.md](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/reports/final_report.md).)*

## 10. Installation & Execution Instructions
1. Clone the repository and create `.venv`:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and confirm `SQL_SERVER=localhost` and `SQL_DATABASE=QuickCommerceDB`.
3. Run the end-to-end Python + SQL pipeline (detailed in [implementation_guide.md](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/docs/implementation_guide.md)).
4. Open `powerbi/Quick_Commerce_Analytics.pbip` in Power BI Desktop, click **Refresh**, save `.pbix`, and capture screenshots into `reports/screenshots/`.

## 11. Limitations & Future Improvements
- **Limitations**: Synthetic single-line-per-order structure in the 50k raw dataset; 10-month window (`Jan–Oct 2026`); no multi-item basket co-occurrence within single orders.
- **Future Improvements**: Incremental SQL refresh scheduling, rider shift-level optimization modeling, cohort churn prediction in Python, and automated Power BI Service workspace publishing.
