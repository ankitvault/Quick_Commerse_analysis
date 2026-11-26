# Basic DAX Measures — Quick Commerce Analytics

All measures live in a dedicated **`_Measures`** table (created via **Home → Enter Data** or `{ BLANK() }`, with its dummy column hidden). Every measure uses **basic, readable DAX** (`SUM`, `DISTINCTCOUNT`, `COUNTROWS`, `AVERAGE`, `CALCULATE`, `DIVIDE`, `DATEADD`).

> **Grain & Policy Rules**:
> - **Sales & Profitability** use `FactOrderItems` filtered to `order_status = "Delivered"`.
> - **Order Counts & Delivery SLA** use `FactOrders` (never `FactOrderItems`) with `DISTINCTCOUNT(FactOrders[order_id])`.
> - **Revenue** = Net merchandise sales after allocated discounts on Delivered orders (excluding fees & tax).

---

## 1. Sales KPIs

```dax
// 1. Total Revenue (Delivered net merchandise sales)
Total Revenue =
CALCULATE(
    SUM(FactOrderItems[net_sales]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 6,310,964.95
```

```dax
// 2. Total Orders (All statuses)
Total Orders =
DISTINCTCOUNT(FactOrders[order_id])
// SQL Benchmark: 50,000
```

```dax
// 3. Total Customers (All customers in DimCustomers)
Total Customers =
DISTINCTCOUNT(DimCustomers[customer_id])
// SQL Benchmark: 12,265
```

```dax
// 4. Delivered Orders
Delivered Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Delivered"
)
// SQL Benchmark: 45,243
```

```dax
// 5. Cancelled Orders
Cancelled Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Cancelled"
)
// SQL Benchmark: 4,757
```

```dax
// 6. Returned Orders (0 in current dataset; keeps dashboard future-proof)
Returned Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Returned"
) + 0
// SQL Benchmark: 0
```

```dax
// 7. Average Order Value (AOV on Delivered orders)
Average Order Value =
DIVIDE([Total Revenue], [Delivered Orders], 0)
// SQL Benchmark: 139.49
```

```dax
// 8. Total Quantity Sold (Delivered units)
Total Quantity Sold =
CALCULATE(
    SUM(FactOrderItems[quantity]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 72,744
```

---

## 2. Profitability KPIs

```dax
// 9. Total Profit (Delivered)
Total Profit =
CALCULATE(
    SUM(FactOrderItems[profit]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 1,278,511.95
```

```dax
// 10. Total Cost (Delivered)
Total Cost =
CALCULATE(
    SUM(FactOrderItems[cost_amount]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 5,032,453.00
```

```dax
// 11. Profit Margin %
Profit Margin % =
DIVIDE([Total Profit], [Total Revenue], 0)
// Format as Percentage (2 decimals) | SQL Benchmark: 20.26%
```

```dax
// 12. Average Profit per Order
Average Profit per Order =
DIVIDE([Total Profit], [Delivered Orders], 0)
// SQL Benchmark: 28.26
```

---

## 3. Discount KPIs

```dax
// 13. Total Discount (Delivered orders)
Total Discount =
CALCULATE(
    SUM(FactOrderItems[discount_allocated]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 397,081.05
```

```dax
// 14. Gross Merchandise Sales (Helper for Discount %)
Gross Merchandise Sales =
CALCULATE(
    SUM(FactOrderItems[gross_sales]),
    FactOrderItems[order_status] = "Delivered"
)
// SQL Benchmark: 6,708,046.00
```

```dax
// 15. Discount Percentage (of Delivered Gross Merchandise Sales)
Discount Percentage =
DIVIDE([Total Discount], [Gross Merchandise Sales], 0)
// Format as Percentage (2 decimals) | SQL Benchmark: 5.92%
```

```dax
// 16. Discounted Orders (Delivered orders with discount > 0)
Discounted Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Delivered",
    FactOrders[discount_amount] > 0
)
// SQL Benchmark: 24,247
```

```dax
// 17. Average Discount per Order (across discounted delivered orders)
Average Discount per Order =
DIVIDE([Total Discount], [Discounted Orders], 0)
// SQL Benchmark: 16.38
```

---

## 4. Delivery KPIs

```dax
// 18. Average Delivery Time (minutes on Delivered orders; ignores NULLs)
Average Delivery Time =
CALCULATE(
    AVERAGE(FactOrders[delivery_minutes]),
    FactOrders[order_status] = "Delivered"
)
// SQL Benchmark: 15.80 min
```

```dax
// 19. On-Time Orders (Helper)
On-Time Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Delivered",
    FactOrders[delivery_status] = "On Time"
)
// SQL Benchmark: 20,635
```

```dax
// 20. On-Time Delivery Rate
On-Time Delivery Rate =
DIVIDE([On-Time Orders], [Delivered Orders], 0)
// Format as Percentage (2 decimals) | SQL Benchmark: 45.61%
```

```dax
// 21. Delayed Orders
Delayed Orders =
CALCULATE(
    DISTINCTCOUNT(FactOrders[order_id]),
    FactOrders[order_status] = "Delivered",
    FactOrders[delivery_status] = "Delayed"
)
// SQL Benchmark: 24,608
```

```dax
// 22. Average Delay Minutes (Delivered orders)
Average Delay Minutes =
CALCULATE(
    AVERAGE(FactOrders[delay_minutes]),
    FactOrders[order_status] = "Delivered"
)
// SQL Benchmark: 1.85 min
```

---

## 5. Customer KPIs

```dax
// 23. Active Customers (Customers with >= 1 Delivered order in current filter)
Active Customers =
CALCULATE(
    DISTINCTCOUNT(FactOrders[customer_id]),
    FactOrders[order_status] = "Delivered"
)
// SQL Benchmark: 12,143
```

```dax
// 24. Repeat Customers (Customers with > 1 Delivered order)
Repeat Customers =
COUNTROWS(
    FILTER(
        VALUES(DimCustomers[customer_id]),
        CALCULATE(
            DISTINCTCOUNT(FactOrders[order_id]),
            FactOrders[order_status] = "Delivered"
        ) > 1
    )
)
// SQL Benchmark: 10,993
```

```dax
// 25. Repeat Customer Rate
Repeat Customer Rate =
DIVIDE([Repeat Customers], [Active Customers], 0)
// Format as Percentage (2 decimals) | SQL Benchmark: 90.53%
```

```dax
// 26. New Customers (Customers in "New" segment)
New Customers =
CALCULATE(
    DISTINCTCOUNT(DimCustomers[customer_id]),
    DimCustomers[customer_segment] = "New"
)
// SQL Benchmark: 3,141
```

```dax
// 27. Average Orders per Customer
Average Orders per Customer =
DIVIDE([Delivered Orders], [Active Customers], 0)
// SQL Benchmark: 3.73
```

---

## 6. Growth & Segment KPIs

```dax
// 28. Previous Month Revenue (Requires DimDate marked as official Date Table)
Previous Month Revenue =
CALCULATE(
    [Total Revenue],
    DATEADD(DimDate[Date], -1, MONTH)
)
```

```dax
// 29. Revenue Growth % (MoM)
Revenue Growth % =
DIVIDE(
    [Total Revenue] - [Previous Month Revenue],
    [Previous Month Revenue],
    BLANK()
)
```

```dax
// 30. Revenue per Customer
Revenue per Customer =
DIVIDE([Total Revenue], [Active Customers], 0)
// SQL Benchmark: 519.72
```

```dax
// 31. Revenue by Customer Segment (Used with DimCustomers[customer_segment] or standalone card)
Revenue by Customer Segment =
[Total Revenue]
// Slicing [Total Revenue] by DimCustomers[customer_segment] yields:
// Regular: 3,177,345.04 | Premium: 1,605,978.40 | New: 1,527,641.51
```
