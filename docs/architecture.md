# System Architecture — Quick Commerce Business Analytics

## End-to-End Data Flow

```mermaid
flowchart LR
    RAW["Raw CSV<br/>quick_commerce_analytics_50000_rows.csv<br/>(50,000 orders, 35 cols)"] --> CLEAN["Python Cleaning & Audit<br/>python/clean_data.py"]
    CLEAN --> STG["Cleaned Staging CSV<br/>quick_commerce_cleaned.csv"]
    STG --> NORM["Relational Normalization<br/>python/normalize_tables.py"]
    NORM --> PROC["7 Normalized CSVs<br/>customers, products, discounts,<br/>orders, order_items, payments, deliveries"]
    PROC --> LOAD["Batch SQL Loader<br/>python/load_sql.py (pyodbc)"]
    LOAD --> SQLDB[("SQL Server 2025<br/>QuickCommerceDB<br/>7 Tables + PK/FK/Checks/Indexes")]
    SQLDB --> VIEWS["SQL Feature Views<br/>vw_FactOrders, vw_FactOrderItems,<br/>vw_CustomerFeatures, vw_ProductFeatures"]
    VIEWS --> PYEXP["Python Feature Export & EDA<br/>feature_engineering.py + analysis.py<br/>(13 Charts + CSV Exports)"]
    VIEWS --> PBIP["Power BI Import Mode<br/>Quick_Commerce_Analytics.pbip<br/>(Star Schema + 31 DAX Measures + 5 Pages)"]
    SQLDB --> VAL["Cross-Layer Validation<br/>validate_data.py + pytest<br/>(30 Reconciliation Checks)"]
```

## Architectural Principles
1. **Separation of Raw vs. Processed Data**: `data/raw/` is strictly read-only; cleaned and normalized datasets live in `data/processed/`, and SQL-extracted feature summaries live in `data/exports/`.
2. **SQL-First Feature Engineering**: Calendar flags (`is_weekend`, `order_month`, `order_day`), SLA delays (`is_delayed`, `delay_minutes`), customer RFM/repeat flags (`vw_CustomerFeatures`), and SKU realized margins (`vw_ProductFeatures`) are computed directly in SQL Server views so Python EDA and Power BI consume identical definitions.
3. **Dual-Fact Star Schema**: `FactOrders` (order grain) and `FactOrderItems` (item grain) never join directly to each other in Power BI; all slicing passes cleanly through shared dimensions (`DimCustomers`, `DimDiscounts`, `DimDate`, `DimCity`) and `DimProducts` (`FactOrderItems` only).
4. **Canonical Financial Policy**: Revenue = Net merchandise sales after allocated discounts on `Delivered` orders only, excluding delivery, surge, packaging fees, and tax. Cancelled orders (`4,757`) remain available for cancellation and operational analysis.
