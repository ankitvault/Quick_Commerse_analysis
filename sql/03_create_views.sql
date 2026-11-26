/* ============================================================================
   03_create_views.sql
   Creates analytical and SQL feature-extraction views in QuickCommerceDB:
     1. dbo.vw_FactOrders       (Grain: 1 row per order = 50,000)
     2. dbo.vw_FactOrderItems   (Grain: 1 row per order item = 50,000; no duplicated order totals)
     3. dbo.vw_CustomerFeatures (Grain: 1 row per customer = 12,265)
     4. dbo.vw_ProductFeatures  (Grain: 1 row per product = 50)

   All views use CREATE OR ALTER VIEW for safe, idempotent re-execution.
   ============================================================================ */

USE QuickCommerceDB;
GO

/* 1. FACT ORDERS VIEW (Order-level grain + SQL-extracted time, discount & SLA features) */
CREATE OR ALTER VIEW dbo.vw_FactOrders AS
SELECT
    o.order_id,
    o.customer_id,
    c.customer_segment,
    o.city,
    o.store_id,
    o.order_channel,
    o.order_datetime,
    o.order_date,
    o.order_time,
    o.order_status,
    o.total_quantity,
    o.total_quantity                                                    AS order_basket_size,
    o.gross_amount,
    o.discount_amount,
    o.net_merchandise_sales,
    o.delivery_fee,
    o.surge_fee,
    o.packaging_fee,
    o.tax_amount,
    o.total_amount,
    o.customer_rating,
    p.payment_method,
    p.payment_status,
    p.payment_amount,
    d.delivery_partner_id,
    d.delivery_distance_km,
    d.delivery_minutes,
    d.promised_delivery_minutes,
    d.delay_minutes,
    d.delivery_status,
    d.delivery_rating,
    d.order_hour,
    o.discount_id,
    o.coupon_code,
    -- SQL-extracted calendar & behavioral features
    DAY(o.order_date)                                                   AS order_day,
    MONTH(o.order_date)                                                 AS order_month,
    DATENAME(MONTH, o.order_date)                                       AS order_month_name,
    DATENAME(WEEKDAY, o.order_date)                                     AS order_day_name,
    CASE
        WHEN DATENAME(WEEKDAY, o.order_date) IN (N'Saturday', N'Sunday') THEN 1
        ELSE 0
    END                                                                 AS is_weekend,
    CASE
        WHEN o.gross_amount > 0
            THEN CAST(ROUND(o.discount_amount * 100.0 / o.gross_amount, 2) AS DECIMAL(6, 2))
        ELSE CAST(0.00 AS DECIMAL(6, 2))
    END                                                                 AS discount_pct,
    CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END            AS is_delivered,
    CASE WHEN o.discount_amount > 0 THEN 1 ELSE 0 END                   AS is_discounted,
    CASE WHEN d.delivery_status = 'Delayed' THEN 1 ELSE 0 END           AS is_delayed
FROM dbo.orders o
INNER JOIN dbo.customers  c ON o.customer_id = c.customer_id
INNER JOIN dbo.payments   p ON o.order_id    = p.order_id
INNER JOIN dbo.deliveries d ON o.order_id    = d.order_id;
GO

/* 2. FACT ORDER ITEMS VIEW (Product-line grain; excludes order-level fees/totals) */
CREATE OR ALTER VIEW dbo.vw_FactOrderItems AS
SELECT
    oi.order_item_id,
    oi.order_id,
    o.customer_id,
    oi.product_id,
    o.discount_id,
    o.order_date,
    o.order_status,
    o.city,
    pr.product_name,
    pr.brand,
    pr.category,
    pr.sub_category,
    oi.quantity,
    oi.unit_price,
    oi.unit_cost,
    oi.gross_sales,
    oi.discount_allocated,
    oi.net_sales,
    oi.cost_amount,
    oi.profit,
    oi.inventory_stock,
    oi.wastage_quantity,
    -- SQL-extracted margin & discount percentage features
    CASE
        WHEN oi.net_sales > 0
            THEN CAST(ROUND(oi.profit * 100.0 / oi.net_sales, 2) AS DECIMAL(8, 2))
        ELSE CAST(0.00 AS DECIMAL(8, 2))
    END                                                                 AS profit_margin_pct,
    CASE
        WHEN oi.gross_sales > 0
            THEN CAST(ROUND(oi.discount_allocated * 100.0 / oi.gross_sales, 2) AS DECIMAL(6, 2))
        ELSE CAST(0.00 AS DECIMAL(6, 2))
    END                                                                 AS item_discount_pct
FROM dbo.order_items oi
INNER JOIN dbo.orders   o  ON oi.order_id   = o.order_id
INNER JOIN dbo.products pr ON oi.product_id = pr.product_id;
GO

/* 3. CUSTOMER FEATURES VIEW (SQL-extracted lifetime frequency, RFM & repeat indicators) */
CREATE OR ALTER VIEW dbo.vw_CustomerFeatures AS
SELECT
    c.customer_id,
    c.customer_segment,
    c.primary_city,
    c.first_order_date,
    COUNT(o.order_id)                                                   AS lifetime_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END)       AS delivered_orders,
    SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END)       AS cancelled_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_merchandise_sales ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN o.total_amount ELSE 0 END)          AS delivered_total_billed,
    CASE
        WHEN SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END) > 0
            THEN CAST(
                ROUND(
                    SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_merchandise_sales ELSE 0 END) * 1.0
                    / SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END),
                    2
                ) AS DECIMAL(12, 2)
            )
        ELSE CAST(0.00 AS DECIMAL(12, 2))
    END                                                                 AS avg_delivered_order_value,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN o.total_quantity ELSE 0 END)        AS delivered_units,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN o.discount_amount ELSE 0 END)       AS delivered_discount_amount,
    SUM(CASE WHEN o.discount_amount > 0 THEN 1 ELSE 0 END)              AS discounted_order_count,
    MAX(o.order_date)                                                   AS last_order_date,
    DATEDIFF(DAY, MIN(o.order_date), MAX(o.order_date))                 AS active_span_days,
    CASE
        WHEN SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END) > 1 THEN 1
        ELSE 0
    END                                                                 AS is_repeat_delivered_customer,
    CASE
        WHEN COUNT(o.order_id) > 1 THEN 1
        ELSE 0
    END                                                                 AS is_repeat_customer
FROM dbo.customers c
LEFT JOIN dbo.orders o ON c.customer_id = o.customer_id
GROUP BY
    c.customer_id,
    c.customer_segment,
    c.primary_city,
    c.first_order_date;
GO

/* 4. PRODUCT FEATURES VIEW (SQL-extracted SKU profitability, margin & wastage summary) */
CREATE OR ALTER VIEW dbo.vw_ProductFeatures AS
SELECT
    pr.product_id,
    pr.product_name,
    pr.brand,
    pr.category,
    pr.sub_category,
    pr.mrp,
    pr.unit_cost_price,
    pr.unit_selling_price,
    CAST(ROUND((pr.unit_selling_price - pr.unit_cost_price) * 100.0 / pr.unit_selling_price, 2) AS DECIMAL(6, 2))
                                                                        AS list_profit_margin_pct,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END)       AS delivered_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.quantity ELSE 0 END)             AS delivered_units_sold,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.gross_sales ELSE 0 END)          AS delivered_gross_sales,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.discount_allocated ELSE 0 END)   AS delivered_discount_amount,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.net_sales ELSE 0 END)            AS delivered_net_sales,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.cost_amount ELSE 0 END)          AS delivered_cost_amount,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.profit ELSE 0 END)               AS delivered_profit,
    CASE
        WHEN SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.net_sales ELSE 0 END) > 0
            THEN CAST(
                ROUND(
                    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.profit ELSE 0 END) * 100.0
                    / SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.net_sales ELSE 0 END),
                    2
                ) AS DECIMAL(8, 2)
            )
        ELSE CAST(0.00 AS DECIMAL(8, 2))
    END                                                                 AS realized_profit_margin_pct,
    SUM(oi.wastage_quantity)                                            AS total_wastage_units
FROM dbo.products pr
LEFT JOIN dbo.order_items oi ON pr.product_id = oi.product_id
LEFT JOIN dbo.orders      o  ON oi.order_id   = o.order_id
GROUP BY
    pr.product_id,
    pr.product_name,
    pr.brand,
    pr.category,
    pr.sub_category,
    pr.mrp,
    pr.unit_cost_price,
    pr.unit_selling_price;
GO
