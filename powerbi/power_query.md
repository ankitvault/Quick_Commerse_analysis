# Power Query M Transformations — Quick Commerce Analytics

## Connection Settings (Import Mode)
1. Open **Power BI Desktop** (`2.160.1151.0` installed).
2. Go to **Home → Get Data → SQL Server**.
3. Enter:
   - **Server**: `localhost` (or your named instance from `.env`)
   - **Database**: `QuickCommerceDB`
   - **Data Connectivity mode**: **Import**
   - **Authentication**: Windows (`Use my current credentials`)
4. Select the 5 primary SQL Server objects:
   - `dbo.customers`
   - `dbo.products`
   - `dbo.discounts`
   - `dbo.vw_FactOrders`
   - `dbo.vw_FactOrderItems`
   *(Optional SQL feature views `dbo.vw_CustomerFeatures` and `dbo.vw_ProductFeatures` are also available for standalone audit visuals.)*

---

## 1. `DimCustomers` (from `dbo.customers`)
Verifies types, trims whitespace, checks nulls on `customer_id`, and enforces unique primary keys.

```powerquery
let
    Source = Sql.Database("localhost", "QuickCommerceDB"),
    dbo_customers = Source{[Schema="dbo", Item="customers"]}[Data],
    TrimmedText = Table.TransformColumns(dbo_customers, {
        {"customer_id", Text.Trim, type text},
        {"customer_segment", Text.Trim, type text},
        {"primary_city", Text.Trim, type text}
    }),
    TypedTable = Table.TransformColumnTypes(TrimmedText, {
        {"customer_id", type text},
        {"customer_segment", type text},
        {"primary_city", type text},
        {"first_order_date", type date}
    }),
    FilteredValidKeys = Table.SelectRows(TypedTable, each [customer_id] <> null and [customer_id] <> ""),
    DeduplicatedKeys = Table.Distinct(FilteredValidKeys, {"customer_id"})
in
    DeduplicatedKeys
```

---

## 2. `DimProducts` (from `dbo.products`)
Verifies monetary decimal types (`Currency.Type`), trims text columns, and enforces unique `product_id`.

```powerquery
let
    Source = Sql.Database("localhost", "QuickCommerceDB"),
    dbo_products = Source{[Schema="dbo", Item="products"]}[Data],
    TrimmedText = Table.TransformColumns(dbo_products, {
        {"product_id", Text.Trim, type text},
        {"product_name", Text.Trim, type text},
        {"brand", Text.Trim, type text},
        {"category", Text.Trim, type text},
        {"sub_category", Text.Trim, type text}
    }),
    TypedTable = Table.TransformColumnTypes(TrimmedText, {
        {"product_id", type text},
        {"product_name", type text},
        {"brand", type text},
        {"category", type text},
        {"sub_category", type text},
        {"mrp", Currency.Type},
        {"unit_cost_price", Currency.Type},
        {"unit_selling_price", Currency.Type}
    }),
    FilteredValidKeys = Table.SelectRows(TypedTable, each [product_id] <> null and [product_id] <> ""),
    DeduplicatedKeys = Table.Distinct(FilteredValidKeys, {"product_id"})
in
    DeduplicatedKeys
```

---

## 3. `DimDiscounts` (from `dbo.discounts`)
Verifies campaign dates, discount values, and unique `discount_id`.

```powerquery
let
    Source = Sql.Database("localhost", "QuickCommerceDB"),
    dbo_discounts = Source{[Schema="dbo", Item="discounts"]}[Data],
    TypedTable = Table.TransformColumnTypes(dbo_discounts, {
        {"discount_id", type text},
        {"coupon_code", type text},
        {"discount_type", type text},
        {"discount_value", type number},
        {"campaign_name", type text},
        {"start_date", type date},
        {"end_date", type date}
    }),
    FilteredValidKeys = Table.SelectRows(TypedTable, each [discount_id] <> null and [discount_id] <> ""),
    DeduplicatedKeys = Table.Distinct(FilteredValidKeys, {"discount_id"})
in
    DeduplicatedKeys
```

---

## 4. `DimDate` (Generated Calendar Dimension: `2026-01-01` to `2026-10-31`)
Covers the exact observed dataset date range (`2026-01-01` to `2026-10-31`). Mark this table as the official Date Table on `[Date]`.

```powerquery
let
    StartDate = #date(2026, 1, 1),
    EndDate = #date(2026, 10, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    DateTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    TypedDate = Table.TransformColumnTypes(DateTable, {{"Date", type date}}),
    AddYear = Table.AddColumn(TypedDate, "Year", each Date.Year([Date]), Int64.Type),
    AddQuarter = Table.AddColumn(AddYear, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    AddMonthNumber = Table.AddColumn(AddQuarter, "Month Number", each Date.Month([Date]), Int64.Type),
    AddMonth = Table.AddColumn(AddMonthNumber, "Month", each Date.MonthName([Date]), type text),
    AddMonthYear = Table.AddColumn(AddMonth, "Month Year", each Date.ToText([Date], "MMM yyyy"), type text),
    AddMonthYearSort = Table.AddColumn(AddMonthYear, "MonthYearSort", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    AddDay = Table.AddColumn(AddMonthYearSort, "Day", each Date.Day([Date]), Int64.Type),
    AddDayName = Table.AddColumn(AddDay, "Day Name", each Date.DayOfWeekName([Date]), type text),
    AddWeekdayNumber = Table.AddColumn(AddDayName, "Weekday Number", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    AddWeekendIndicator = Table.AddColumn(
        AddWeekdayNumber,
        "Weekend Indicator",
        each if Date.DayOfWeek([Date], Day.Monday) >= 5 then "Weekend" else "Weekday",
        type text
    )
in
    AddWeekendIndicator
```

---

## 5. `FactOrders` (from `dbo.vw_FactOrders`)
Removes redundant dimension attributes (`customer_segment`, `coupon_code`) so slicers flow from `DimCustomers` and `DimDiscounts`, while retaining order-level `city` (since customers order across multiple cities) and SQL-extracted SLA/time features.

```powerquery
let
    Source = Sql.Database("localhost", "QuickCommerceDB"),
    dbo_vw_FactOrders = Source{[Schema="dbo", Item="vw_FactOrders"]}[Data],
    RemovedRedundantCols = Table.RemoveColumns(dbo_vw_FactOrders, {"customer_segment", "coupon_code"}),
    TypedTable = Table.TransformColumnTypes(RemovedRedundantCols, {
        {"order_id", type text},
        {"customer_id", type text},
        {"city", type text},
        {"store_id", type text},
        {"order_channel", type text},
        {"order_datetime", type datetime},
        {"order_date", type date},
        {"order_time", type time},
        {"order_status", type text},
        {"total_quantity", Int64.Type},
        {"order_basket_size", Int64.Type},
        {"gross_amount", Currency.Type},
        {"discount_amount", Currency.Type},
        {"net_merchandise_sales", Currency.Type},
        {"delivery_fee", Currency.Type},
        {"surge_fee", Currency.Type},
        {"packaging_fee", Currency.Type},
        {"tax_amount", Currency.Type},
        {"total_amount", Currency.Type},
        {"customer_rating", type number},
        {"payment_method", type text},
        {"payment_status", type text},
        {"payment_amount", Currency.Type},
        {"delivery_partner_id", type text},
        {"delivery_distance_km", type number},
        {"delivery_minutes", Int64.Type},
        {"promised_delivery_minutes", Int64.Type},
        {"delay_minutes", Int64.Type},
        {"delivery_status", type text},
        {"delivery_rating", type number},
        {"order_hour", Int64.Type},
        {"discount_id", type text},
        {"order_day", Int64.Type},
        {"order_month", Int64.Type},
        {"order_month_name", type text},
        {"order_day_name", type text},
        {"is_weekend", Int64.Type},
        {"discount_pct", type number},
        {"is_delivered", Int64.Type},
        {"is_discounted", Int64.Type},
        {"is_delayed", Int64.Type}
    }),
    FilteredValidOrders = Table.SelectRows(TypedTable, each [order_id] <> null)
in
    FilteredValidOrders
```

---

## 6. `FactOrderItems` (from `dbo.vw_FactOrderItems`)
Removes redundant product dimension text columns (`product_name`, `brand`, `category`, `sub_category`) so product slicing flows cleanly from `DimProducts` without duplicating attributes.

```powerquery
let
    Source = Sql.Database("localhost", "QuickCommerceDB"),
    dbo_vw_FactOrderItems = Source{[Schema="dbo", Item="vw_FactOrderItems"]}[Data],
    RemovedRedundantCols = Table.RemoveColumns(
        dbo_vw_FactOrderItems,
        {"product_name", "brand", "category", "sub_category"}
    ),
    TypedTable = Table.TransformColumnTypes(RemovedRedundantCols, {
        {"order_item_id", type text},
        {"order_id", type text},
        {"customer_id", type text},
        {"product_id", type text},
        {"discount_id", type text},
        {"order_date", type date},
        {"order_status", type text},
        {"city", type text},
        {"quantity", Int64.Type},
        {"unit_price", Currency.Type},
        {"unit_cost", Currency.Type},
        {"gross_sales", Currency.Type},
        {"discount_allocated", Currency.Type},
        {"net_sales", Currency.Type},
        {"cost_amount", Currency.Type},
        {"profit", Currency.Type},
        {"inventory_stock", Int64.Type},
        {"wastage_quantity", Int64.Type},
        {"profit_margin_pct", type number},
        {"item_discount_pct", type number}
    }),
    FilteredValidItems = Table.SelectRows(TypedTable, each [order_item_id] <> null)
in
    FilteredValidItems
```

---

## Power Query Data Quality Verification Checklist
- **Null Check**: Only `FactOrders[customer_rating]`, `FactOrders[delivery_rating]`, `FactOrders[delivery_minutes]`, and `FactOrders[delay_minutes]` contain legitimate nulls (`11,510` unrated orders and `4,757` cancelled deliveries).
- **Duplicate Key Check**: `DimCustomers[customer_id]` (`12,265`), `DimProducts[product_id]` (`50`), `DimDiscounts[discount_id]` (`6`), and `DimDate[Date]` (`304`) are guaranteed 100% unique via `Table.Distinct`.
- **Financial Type Check**: All monetary columns use `Currency.Type` (`Fixed Decimal`) to avoid floating-point rounding drift.
