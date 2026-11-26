# Power BI Star Schema Data Model — Quick Commerce Analytics

## Architecture Overview
This model implements a **dual-fact Star Schema** with **single-direction, one-to-many active relationships** and **no direct fact-to-fact relationship**, eliminating ambiguous filter paths while preserving exact grain.

```mermaid
flowchart TD
    DC["DimCustomers (12,265)"] -->|"1 : * (customer_id)"| FO["FactOrders (50,000)"]
    DC -->|"1 : * (customer_id)"| FOI["FactOrderItems (50,000)"]
    DP["DimProducts (50)"] -->|"1 : * (product_id)"| FOI
    DD["DimDiscounts (6)"] -->|"1 : * (discount_id)"| FO
    DD -->|"1 : * (discount_id)"| FOI
    DT["DimDate (304)"] -->|"1 : * (Date -> order_date)"| FO
    DT -->|"1 : * (Date -> order_date)"| FOI
    DCY["DimCity (8)"] -->|"1 : * (city)"| FO
    DCY -->|"1 : * (city)"| FOI
```

---

## Tables & Grain

| Table | Type | Source | Rows | Primary Key / Grain |
|---|---|---|---:|---|
| `DimCustomers` | Dimension | `dbo.customers` | 12,265 | `customer_id` (1 row per unique customer) |
| `DimProducts` | Dimension | `dbo.products` | 50 | `product_id` (1 row per unique SKU) |
| `DimDiscounts` | Dimension | `dbo.discounts` | 6 | `discount_id` (1 row per coupon campaign incl. `DISC-00` `NONE`) |
| `DimDate` | Date Dimension | Power Query M (`2026-01-01`–`2026-10-31`) | 304 | `Date` (official Power BI Date Table) |
| `DimCity` | Conformed Dimension | `DISTINCT(dbo.orders[city])` | 8 | `city` (ensures Page 1 City slicer filters both fact tables identically) |
| `FactOrders` | Fact | `dbo.vw_FactOrders` | 50,000 | `order_id` (1 row per order: counts, delivery SLA, payment, order-level totals) |
| `FactOrderItems` | Fact | `dbo.vw_FactOrderItems` | 50,000 | `order_item_id` (1 row per line item: units, net sales, cost, profit) |
| `_Measures` | Measures Table | Calculated Table `{ BLANK() }` | 1 | Houses all organized DAX KPIs (dummy column hidden) |

> **Why `DimCity` is included**: In `QuickCommerceDB`, customers frequently place orders across multiple cities (`10,935` of `12,265` customers ordered in >1 city). Slicing by `DimCustomers[primary_city]` would misalign city revenue against `orders.city`, while slicing by `FactOrders[city]` alone would not filter `FactOrderItems` measures. Conforming `DimCity[city]` to both `FactOrders[city]` and `FactOrderItems[city]` keeps the model a strict single-direction star schema and ensures Power BI city totals reconcile 100% with SQL (`Q4`, `Q19`).

---

## Relationships Configuration

| From (1-Side) | To (*-Side) | Cardinality | Cross-Filter Direction | Active |
|---|---|---|---|---|
| `DimCustomers[customer_id]` | `FactOrders[customer_id]` | One-to-Many (`1:*`) | Single (`DimCustomers` → `FactOrders`) | Yes |
| `DimCustomers[customer_id]` | `FactOrderItems[customer_id]` | One-to-Many (`1:*`) | Single (`DimCustomers` → `FactOrderItems`) | Yes |
| `DimProducts[product_id]` | `FactOrderItems[product_id]` | One-to-Many (`1:*`) | Single (`DimProducts` → `FactOrderItems`) | Yes |
| `DimDiscounts[discount_id]` | `FactOrders[discount_id]` | One-to-Many (`1:*`) | Single (`DimDiscounts` → `FactOrders`) | Yes |
| `DimDiscounts[discount_id]` | `FactOrderItems[discount_id]` | One-to-Many (`1:*`) | Single (`DimDiscounts` → `FactOrderItems`) | Yes |
| `DimDate[Date]` | `FactOrders[order_date]` | One-to-Many (`1:*`) | Single (`DimDate` → `FactOrders`) | Yes |
| `DimDate[Date]` | `FactOrderItems[order_date]` | One-to-Many (`1:*`) | Single (`DimDate` → `FactOrderItems`) | Yes |
| `DimCity[city]` | `FactOrders[city]` | One-to-Many (`1:*`) | Single (`DimCity` → `FactOrders`) | Yes |
| `DimCity[city]` | `FactOrderItems[city]` | One-to-Many (`1:*`) | Single (`DimCity` → `FactOrderItems`) | Yes |

### Ambiguity & Filter-Path Verification
1. **No direct `FactOrders` ↔ `FactOrderItems` relationship**: Prevents circular or many-to-many paths and stops order-level totals (`delivery_fee`, `tax_amount`, `total_amount`) from being multiplied across line items.
2. **No bidirectional filtering**: All 9 relationships are strictly single-direction from Dimension (`1`) to Fact (`*`).
3. **Grain Separation Rule**:
   - Use `FactOrders` for order counts (`Total Orders`, `Delivered Orders`, `Cancelled Orders`), `Average Order Value`, payment counts, and all delivery SLA measures.
   - Use `FactOrderItems` for merchandise revenue (`Total Revenue`), `Total Quantity Sold`, `Total Cost`, `Total Profit`, `Profit Margin %`, and product/category breakdowns.
   - Note that `DimProducts` filters `FactOrderItems` only—do not place order-level delivery metrics on visuals sliced by `DimProducts[category]`.

---

## `DimDate` Official Configuration
1. Right-click `DimDate` → **Mark as date table** → select `DimDate[Date]`.
2. Configure **Sort by Column**:
   - `DimDate[Month]` → sort by `DimDate[Month Number]`
   - `DimDate[Month Year]` → sort by `DimDate[MonthYearSort]`
   - `DimDate[Day Name]` → sort by `DimDate[Weekday Number]`
3. Hide technical sort/key columns from Report View (`MonthYearSort`, foreign keys on fact tables such as `FactOrders[discount_id]`, `FactOrderItems[order_id]`, `FactOrderItems[product_id]`, `FactOrderItems[discount_id]`, `FactOrderItems[customer_id]`).
