# Database Schema Documentation (`QuickCommerceDB`)

- **Engine**: Microsoft SQL Server 2025 (RTM `17.0.1000.7`, X64) on `localhost`
- **Database Name**: `QuickCommerceDB`
- **DDL Scripts**: [01_create_database.sql](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/sql/01_create_database.sql), [02_create_tables.sql](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/sql/02_create_tables.sql)

## Entity-Relationship Diagram

```mermaid
erDiagram
    customers ||--o{ orders : places
    discounts ||--o{ orders : applies_to
    orders ||--|{ order_items : contains
    products ||--o{ order_items : ordered_in
    orders ||--|| payments : paid_by
    orders ||--|| deliveries : fulfilled_by
```

## Tables Summary

| Table | Rows | Primary Key | Foreign Keys / Unique Constraints | Purpose |
|---|---:|---|---|---|
| `dbo.customers` | 12,265 | `PK_customers (customer_id)` | `CK_customers_segment` (`New`, `Regular`, `Premium`) | Unique customer master & primary city |
| `dbo.products` | 50 | `PK_products (product_id)` | Positive `mrp`, `unit_cost_price`, `unit_selling_price`; `mrp >= unit_selling_price` | SKU catalog & unit pricing |
| `dbo.discounts` | 6 | `PK_discounts (discount_id)` | `UQ_discounts_coupon_code`, date & value checks | Promotional coupon master (`DISC-00`–`DISC-05`) |
| `dbo.orders` | 50,000 | `PK_orders (order_id)` | `FK_orders_customers`, `FK_orders_discounts`, status & non-negative amount checks | Order header, fees, tax & status |
| `dbo.order_items` | 50,000 | `PK_order_items (order_item_id)` | `FK_order_items_orders`, `FK_order_items_products`, positive qty/price checks | Line-item revenue, cost, profit & stock |
| `dbo.payments` | 50,000 | `PK_payments (payment_id)` | `UQ_payments_order_id` (enforces 1:1), `FK_payments_orders` | 1:1 payment method, status & amount |
| `dbo.deliveries` | 50,000 | `PK_deliveries (delivery_id)` | `UQ_deliveries_order_id` (enforces 1:1), `FK_deliveries_orders` | 1:1 partner, distance, promised vs actual SLA |

## Analytical Views ([03_create_views.sql](file:///C:/Users/DELL/Desktop/CodeBook/Quick_commerse_practice/sql/03_create_views.sql))
- **`dbo.vw_FactOrders`** (`50,000` rows): Order-grain fact view combining `orders`, `customers`, `payments`, and `deliveries` with SQL-extracted calendar, discount %, basket size, and SLA flags.
- **`dbo.vw_FactOrderItems`** (`50,000` rows): Product-line fact view combining `order_items`, `orders`, and `products` (excludes order-level fees/taxes to prevent double-counting) with `profit_margin_pct` and `item_discount_pct`.
- **`dbo.vw_CustomerFeatures`** (`12,265` rows): Customer-grain behavioral summary with lifetime orders, delivered revenue, AOV, active span days, and repeat flags.
- **`dbo.vw_ProductFeatures`** (`50` rows): SKU-grain profitability summary with list vs. realized profit margin %, units sold, and wastage.

## Indexes Created
- `IX_orders_customer_id`, `IX_orders_discount_id`, `IX_orders_date_city_status`
- `IX_order_items_order_id`, `IX_order_items_product_id`
- `IX_payments_method_status`
- `IX_deliveries_status_hour`
