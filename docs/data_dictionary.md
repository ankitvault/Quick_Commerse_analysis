# Data Dictionary — Quick Commerce Business Analytics

> **Synthetic Data Notice**: All records originate from the synthetic raw dataset `data/raw/quick_commerce_analytics_50000_rows.csv` (`50,000` orders from `2026-01-01` to `2026-10-31`) and do not represent actual Zepto or Blinkit transactions.

## 1. `customers` (`12,265` rows)
| Column | SQL Type | Description |
|---|---|---|
| `customer_id` | `VARCHAR(20)` | Primary Key (`CUST-00001`..`CUST-15000`) |
| `customer_segment` | `VARCHAR(20)` | Customer tier: `New`, `Regular`, or `Premium` |
| `primary_city` | `VARCHAR(50)` | Customer's most frequent ordering city |
| `first_order_date` | `DATE` | Earliest observed order date for the customer |

## 2. `products` (`50` rows)
| Column | SQL Type | Description |
|---|---|---|
| `product_id` | `VARCHAR(20)` | Primary Key (`PRD-101`..`PRD-810`) |
| `product_name` | `VARCHAR(150)` | SKU display name and pack size |
| `brand` | `VARCHAR(60)` | Product brand |
| `category` | `VARCHAR(80)` | Top-level product category (10 categories) |
| `sub_category` | `VARCHAR(80)` | Product subcategory |
| `mrp` | `DECIMAL(10,2)` | Maximum Retail Price per unit (₹) |
| `unit_cost_price` | `DECIMAL(10,2)` | Wholesale/procurement unit cost (₹) |
| `unit_selling_price` | `DECIMAL(10,2)` | Catalog selling price per unit before coupon discount (₹) |

## 3. `discounts` (`6` rows)
| Column | SQL Type | Description |
|---|---|---|
| `discount_id` | `VARCHAR(20)` | Primary Key (`DISC-00`–`DISC-05`) |
| `coupon_code` | `VARCHAR(30)` | Unique coupon code (`NONE`, `QUICK10`, `SAVE15`, `FESTIVE20`, `SUPER25`, `WELCOME50`) |
| `discount_type` | `VARCHAR(30)` | `None / Auto`, `Percentage`, or `Flat/Capped` |
| `discount_value` | `DECIMAL(10,2)` | Campaign face discount rate or cap |
| `campaign_name` | `VARCHAR(100)` | Business campaign label |
| `start_date` / `end_date` | `DATE` | Observed active date bounds in 2026 |

## 4. `orders` (`50,000` rows)
| Column | SQL Type | Description |
|---|---|---|
| `order_id` | `VARCHAR(30)` | Primary Key (`ORD-2026-100001`..`ORD-2026-150000`) |
| `customer_id` | `VARCHAR(20)` | Foreign Key → `customers(customer_id)` |
| `order_datetime` / `order_date` / `order_time` | `DATETIME2` / `DATE` / `TIME` | Order timestamp components |
| `city` | `VARCHAR(50)` | Order fulfillment city (8 cities) |
| `store_id` | `VARCHAR(30)` | Dark store ID (`240` unique stores) |
| `discount_id` / `coupon_code` | `VARCHAR` | Foreign Key → `discounts(discount_id)` & coupon code |
| `order_channel` | `VARCHAR(30)` | Ordering channel (`App`, `Web`, etc.) |
| `order_status` | `VARCHAR(20)` | `Delivered` (`45,243`) or `Cancelled` (`4,757`) |
| `total_quantity` | `INT` | Units ordered |
| `gross_amount` | `DECIMAL(12,2)` | `quantity * unit_selling_price` |
| `discount_amount` | `DECIMAL(12,2)` | Total order discount (`quantity * raw_unit_discount`) |
| `net_merchandise_sales` | `DECIMAL(12,2)` | `gross_amount - discount_amount` (Canonical Revenue basis when Delivered) |
| `delivery_fee`, `surge_fee`, `packaging_fee`, `tax_amount` | `DECIMAL(10,2)` | Order-level ancillary fees and taxes |
| `total_amount` | `DECIMAL(12,2)` | `net_merchandise_sales + delivery_fee + surge_fee + packaging_fee + tax_amount` |
| `customer_rating` | `DECIMAL(3,1)` | Optional customer rating `2.0`–`5.0` (`11,510` nulls) |

## 5. `order_items` (`50,000` rows)
| Column | SQL Type | Description |
|---|---|---|
| `order_item_id` | `VARCHAR(30)` | Primary Key (`ITEM-000001`..`ITEM-050000`) |
| `order_id` / `product_id` | `VARCHAR` | Foreign Keys → `orders` and `products` |
| `quantity` | `INT` | Units purchased (`>= 1`) |
| `unit_price` / `unit_cost` | `DECIMAL(10,2)` | Unit selling price & unit cost |
| `gross_sales` | `DECIMAL(12,2)` | `quantity * unit_price` |
| `discount_allocated` | `DECIMAL(12,2)` | Allocated order discount |
| `net_sales` | `DECIMAL(12,2)` | `gross_sales - discount_allocated` |
| `cost_amount` | `DECIMAL(12,2)` | `quantity * unit_cost` |
| `profit` | `DECIMAL(12,2)` | `net_sales - cost_amount` |
| `inventory_stock`, `wastage_quantity` | `INT` | Store stock snapshot & wastage units |

## 6. `payments` (`50,000` rows, 1:1 with `orders`)
| Column | SQL Type | Description |
|---|---|---|
| `payment_id` | `VARCHAR(30)` | Primary Key (`PAY-000001`..`PAY-050000`) |
| `order_id` | `VARCHAR(30)` | Unique Foreign Key → `orders(order_id)` |
| `payment_method` | `VARCHAR(30)` | `UPI`, `Card`, `Wallet`, or `COD` |
| `payment_status` | `VARCHAR(20)` | `Success`, `Failed`, or `Refunded` |
| `payment_amount` | `DECIMAL(12,2)` | Reconciles 100% with `orders.total_amount` |
| `transaction_datetime` | `DATETIME2(0)` | Payment timestamp |

## 7. `deliveries` (`50,000` rows, 1:1 with `orders`)
| Column | SQL Type | Description |
|---|---|---|
| `delivery_id` | `VARCHAR(30)` | Primary Key (`DEL-000001`..`DEL-050000`) |
| `order_id` | `VARCHAR(30)` | Unique Foreign Key → `orders(order_id)` |
| `delivery_partner_id` | `VARCHAR(20)` | Rider ID (`DP-xxxx`) |
| `delivery_distance_km` | `DECIMAL(6,2)` | Store-to-customer distance (km) |
| `promised_delivery_minutes` | `INT` | Promised ETA (`estimated_delivery_minutes`) |
| `delivery_minutes` | `INT` | Actual delivery minutes (`NULL` for `Cancelled` orders) |
| `delivery_status` | `VARCHAR(20)` | `On Time` (`20,635`), `Delayed` (`24,608`), or `Cancelled` (`4,757`) |
| `order_hour` | `TINYINT` | Hour of day (`0`–`23`) |
| `delay_minutes` | `INT` | `MAX(0, delivery_minutes - promised_delivery_minutes)` (`NULL` if Cancelled) |
| `delivery_rating` | `DECIMAL(3,1)` | Optional rider rating `2.0`–`5.0` (`11,510` nulls) |
