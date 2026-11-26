# Implementation Guide — Python, SQL Server & Power BI

## 1. Python Environment & Pipeline Execution
1. Activate the project virtual environment:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. Run the pipeline steps in order from the repository root:
   ```powershell
   # Step 1: Clean and audit the 50,000-row raw CSV
   python -m python.clean_data

   # Step 2: Normalize cleaned dataset into 7 relational CSV tables in data/processed/
   python -m python.normalize_tables

   # Step 3: Load 7 tables into SQL Server QuickCommerceDB (idempotent; --reset to reload)
   python -m python.load_sql

   # Step 4: Extract SQL feature views into data/exports/
   python -m python.feature_engineering

   # Step 5: Generate 13 EDA charts in reports/eda/ and eda_summary.md
   python -m python.analysis

   # Step 6: Validate Python vs. SQL reconciliation (30 automated checks)
   python -m python.validate_data

   # Step 7: Run automated pytest suite
   pytest -v
   ```

---

## 2. SQL Server Execution Order (SSMS)
1. Copy `.env.example` to `.env` if customizing `SQL_SERVER` (defaults to `localhost`, Windows Authentication, `ODBC Driver 18 for SQL Server`).
2. Execute SQL scripts in order:
   - `sql/01_create_database.sql` — Creates `QuickCommerceDB`.
   - `sql/02_create_tables.sql` — Creates all 7 normalized tables, constraints, and indexes.
   - *(Run `python -m python.load_sql` to populate the 7 tables safely.)*
   - `sql/03_create_views.sql` — Creates `vw_FactOrders`, `vw_FactOrderItems`, `vw_CustomerFeatures`, `vw_ProductFeatures`.
   - `sql/04_business_queries.sql` — Executes 24 core KPI & business queries.
   - `sql/05_validation_queries.sql` — Executes 23 automated SQL integrity & reconciliation checks.
   - `sql/06_advanced_analytics.sql` — Executes 6 CTE / window-function analytical queries.

---

## 3. Power BI Desktop Guide (`Quick_Commerce_Analytics.pbip` → `.pbix`)
An editable **Power BI Project** ([Quick_Commerce_Analytics.pbip](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/powerbi/Quick_Commerce_Analytics.pbip)) has been generated with:
- **Semantic Model (`Quick_Commerce_Analytics.SemanticModel`)**: 8 tables (`DimCustomers`, `DimProducts`, `DimDiscounts`, `DimDate`, `DimCity`, `FactOrders`, `FactOrderItems`, `_Measures`), all 9 single-direction 1:many relationships, and all 31 basic DAX measures.
- **Report (`Quick_Commerce_Analytics.Report`)**: 5 report pages (`Executive Overview`, `Product Analytics`, `Customer Analytics`, `Delivery Operations`, `Discount & Payment Analytics`).

### Manual Steps Required in Power BI Desktop
1. Open `powerbi/Quick_Commerce_Analytics.pbip` in **Power BI Desktop** (`2.160.1151.0`).
2. Click **Home → Refresh** (accept Windows Authentication for `localhost` / `QuickCommerceDB` on prompt) to import all 50,000 orders and populate visuals.
3. Verify `DimDate` is marked as Date Table (`Table tools → Mark as date table → Date`), and add any desired report-level **Tooltip page**, **Drill-through filter** (drag `DimCity[city]` or `DimProducts[category]` into Drill-through well), and **Conditional Formatting** (data bars / color scales on profit margin & delay %).
4. Check KPI cards against `data/exports/sql_kpi_summary.csv` (`Total Revenue = ₹6,310,964.95`, `Total Profit = ₹1,278,511.95`, `Delivered Orders = 45,243`, `On-Time Delivery Rate = 45.61%`).
5. Save as `powerbi/Quick_Commerce_Analytics.pbix` (**File → Save as**) and export 5 dashboard screenshots into `reports/screenshots/` for your GitHub `README.md`.
