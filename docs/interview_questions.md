# Interview Preparation Guide — Quick Commerce Business Analytics

---

## 1. Elevator Pitches & Resume Summary

### 2-Minute Project Introduction
> "I built an end-to-end Quick Commerce Business Analytics project simulating a Zepto/Blinkit-style 10-minute delivery business using a synthetic 50,000-order dataset across 8 Indian cities from January to October 2026. Rather than analyzing a flat CSV in isolation, I audited and cleaned the raw file in Python, normalized it into 7 relational tables, loaded them into Microsoft SQL Server (`QuickCommerceDB`) with strict primary/foreign keys and check constraints, and built SQL views (`vw_FactOrders`, `vw_FactOrderItems`, `vw_CustomerFeatures`, `vw_ProductFeatures`) to extract timing, SLA delay, profit margin, and repeat-buyer features. Finally, I connected Power BI Desktop in Import Mode to build a Star Schema with 31 DAX measures and 5 interactive dashboards, and verified exact metric parity across Python, SQL, and Power BI—identifying actionable profit and delivery improvements worth over ₹1 lakh in potential recovery."

### 5-Minute Technical Walkthrough
1. **Cleaning & Normalization (`clean_data.py`, `normalize_tables.py`)**: Discovered that `discount_amount` in the raw 50k CSV was stored **per unit**, so `total_amount = qty * (unit_selling_price - discount_amount) + fees + tax` reconciled to `0.0000` across all 50,000 rows. Separated the flat CSV into 7 normalized tables (`12,265` customers, `50` products, `6` coupon records, `50,000` orders/items/payments/deliveries) and retained legitimate nulls (`11,510` unrated orders and `NULL` delivery minutes for `4,757` cancelled orders).
2. **SQL Server Engineering (`01`–`06` SQL scripts + `load_sql.py`)**: Loaded tables via `pyodbc` `fast_executemany` in dependency order with duplicate-safe checks and `--reset` protection. Built 4 views preserving exact grain (`vw_FactOrders` vs. `vw_FactOrderItems`), 24 business queries, 23 validation checks, and 6 advanced window-function queries (`LAG`, `LEAD`, `ROW_NUMBER`, `RANK`, running totals).
3. **Power BI Star Schema & DAX (`powerbi/`)**: Built a dual-fact Star Schema with 9 single-direction `1:*` relationships (including conformed `DimCity` because `10,935` customers ordered across multiple cities), avoiding any direct fact-to-fact relationship. Created 31 basic DAX measures (`CALCULATE`, `DIVIDE`, `DISTINCTCOUNT`, `DATEADD`).
4. **Testing & Reconciliation (`validate_data.py`, `pytest`)**: Ran 30 automated checks confirming `0.00` variance between Python CSVs and SQL Server (`₹6,310,964.95` Delivered Revenue, `₹1,278,511.95` Delivered Profit).

### 5-Minute Business Walkthrough
- **Revenue & Growth**: `₹6.31M` net revenue across `45,243` delivered orders (`9.51%` cancellation rate), peaking in October (`₹661K`) and concentrated `66.28%` in Bengaluru, Mumbai, and Delhi NCR.
- **Profitability Trap**: Overall profit margin is `20.26%`, but `WELCOME50` (`₹175.1K` discount burn) crushes margin to `7.54%` (dragging `New` segment margin to `15.98%` vs. `21.74%` `Premium`), and `100% Promo-Only` customers earn `14.92%` margin vs. `25.30%` for full-price buyers.
- **Delivery SLA Crisis**: `54.39%` of delivered orders missed promised ETA (`15.80` min actual vs. `14.85` min promised), peaking at `59.6%` delayed at 7 PM (`19:00`), causing delivery ratings to drop from `4.73★` (On Time) to `3.69★` (Delayed) (`r = -0.735`).

### Resume Project Bullets
- **Quick Commerce Business Analytics (Python, SQL Server, Power BI)**
  - Normalized a 50,000-order synthetic quick-commerce dataset into 7 relational tables in SQL Server (`QuickCommerceDB`) with PK/FK/Check constraints and batch `pyodbc` ETL, reconciling `₹6.31M` net revenue with `0.00` discrepancy across 30 automated validation checks.
  - Engineered SQL views (`vw_FactOrders`, `vw_FactOrderItems`, `vw_CustomerFeatures`, `vw_ProductFeatures`) and wrote 30+ T-SQL queries (CTEs, `LAG`/`LEAD`, `RANK`, running totals) plus 13 Python EDA visualizations.
  - Designed a Power BI Import Mode Star Schema with 31 DAX measures across 5 dashboards, uncovering `WELCOME50` margin compression (`7.54%` vs. `24.40%` organic) and peak-hour delivery delays (`59.6%` at 7 PM; `r = -0.735` rating impact).

---

## 2. Technical & Business Q&A

### Python
1. **Why did you use Pandas and NumPy?**  
   Vectorized operations in Pandas/NumPy audited 50,000 rows (`total_amount` formula verification, IQR outlier calculation, multi-table normalization) in under 2 seconds with clean reproducibility.
2. **How did you handle missing values?**  
   Audited all nulls first (`clean_data.py`): found `11,510` nulls in `customer_rating` and `delivery_rating` (`23.02%`) representing legitimately unrated orders, plus set `delivery_minutes` and `delay_minutes` to `NULL` on `4,757` cancelled orders so they never pull down average delivery times.
3. **How did you detect outliers, and why didn't you drop them?**  
   Used the `1.5 × IQR` rule (`inspect_outliers_iqr()`), identifying e.g. `2,712` (`5.42%`) high-value orders above `₹433.70`. I retained them because high-basket quick-commerce orders (e.g., cooking oil/rice/meat bundles) are valid business transactions—dropping them would understate real revenue.
4. **How did you calculate profitability?**  
   `gross_sales = quantity × unit_selling_price`, `discount_allocated = quantity × per_unit_discount`, `net_sales = gross_sales - discount_allocated`, `cost_amount = quantity × unit_cost_price`, and `profit = net_sales - cost_amount`, summed strictly on `Delivered` orders.

### SQL
5. **Why create 7 normalized tables instead of keeping one flat CSV?**  
   Normalization (3NF) eliminates update/duplication anomalies (e.g., product prices/brands repeated 50,000 times, customer segments repeated across orders), enforces referential integrity via FKs, enforces 1:1 payment/delivery guarantees via `UNIQUE(order_id)`, and speeds up indexed queries.
6. **Difference between `WHERE` and `HAVING`?**  
   `WHERE` filters raw rows *before* grouping (e.g., `WHERE o.order_status = 'Delivered'`), whereas `HAVING` filters aggregated groups *after* `GROUP BY` (e.g., `HAVING COUNT(*) >= 150` in `A5` to exclude low-volume dark stores).
7. **Difference between `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()`?**  
   For identical ties, `ROW_NUMBER()` assigns unique sequential integers (`1, 2, 3`), `RANK()` assigns the same rank and skips gaps (`1, 1, 3`), and `DENSE_RANK()` assigns the same rank without gaps (`1, 1, 2`). Demonstrated together in `06_advanced_analytics.sql` (`A2`).
8. **How did you prevent duplicate revenue calculations in SQL & Power BI?**  
   Separated `vw_FactOrders` (order grain) from `vw_FactOrderItems` (item grain), never duplicated order-level fees/taxes into item rows, and enforced one-to-many single-direction relationships in Power BI with no direct fact-to-fact join.

### Power BI
9. **Import Mode vs. DirectQuery — why Import Mode?**  
   Import Mode loads compressed data into Power BI's VertiPaq in-memory engine for sub-second slicing, full DAX support (including `DATEADD` time intelligence), and offline portability for 50,000 rows, whereas DirectQuery sends live SQL per visual interaction and limits some DAX functions.
10. **What is Filter Context and `CALCULATE`?**  
    Filter context is the set of active filters from slicers, rows, columns, and relationships before a measure evaluates. `CALCULATE` modifies that filter context—for instance, `CALCULATE(SUM(FactOrderItems[net_sales]), FactOrderItems[order_status] = "Delivered")` forces revenue to count only delivered orders regardless of external filters.
11. **Why did you add `DimCity` to the Star Schema?**  
    Data profiling showed `10,935` of `12,265` customers ordered in more than one city. Using `DimCustomers[primary_city]` wouldn't match order-level city revenue, so conforming `DimCity[city]` to both `FactOrders` and `FactOrderItems` lets Page 1's City slicer filter orders, SLA, revenue, and profit identically.

### Business Analysis
12. **What is AOV, and what is it here?**  
    Average Order Value = `Total Delivered Net Revenue / Delivered Orders` = `₹6,310,964.95 / 45,243 = ₹139.49` (or `₹179.43` including delivery/surge/packaging fees and taxes).
13. **How do you evaluate discount effectiveness?**  
    Don't look at revenue alone—compare **profit margin %** and **promo dependency cohorts**. `WELCOME50` drove `₹748.7K` revenue but compressed margin to `7.54%` (vs. `24.40%` organic), and `100% Promo-Only` customers earned `14.92%` margin vs. `25.30%` for full-price buyers.
14. **How would you reduce delivery delays?**  
    Target peak `18:00`–`21:00` hours (`57.05%`–`59.6%` delayed) and bottleneck stores (`DS-MUM-42` at `63.77%`, `DS-MUM-05` at `63.21%`) via peak rider shift incentives, 15-minute pre-rush picker staging, and realistic dynamic ETA buffers (+2 min during rush hours).
15. **Realistic Interviewer Follow-up Questions**:
    - *"Why is your Repeat Customer Rate 90.53%—isn't that high?"* → Yes, in this synthetic dataset customers averaged `3.73` orders over 10 months, so `90.53%` bought 2+ times, *yet* the average gap between orders is `56.2` days (`A4`), showing opportunity to increase purchase *frequency* rather than just first-repeat conversion.
    - *"How did you verify Power BI numbers match SQL?"* → Cross-checked all 27 KPIs exported in `data/exports/sql_kpi_summary.csv` against exact DAX definitions and automated `30` Python-vs-SQL reconciliation checks (`0.00` diff).
