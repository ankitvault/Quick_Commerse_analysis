/* ============================================================================
   05_validation_queries.sql
   Automated SQL Server Data-Quality, Integrity, View-Grain & Financial
   Reconciliation Validation Suite for QuickCommerceDB.
   Every check should return issue_count = 0 (status = 'PASS').
   ============================================================================ */

USE QuickCommerceDB;
GO

/* 1. Row Count Summary Across Base Tables & Views */
SELECT 'customers'            AS object_name, COUNT(*) AS row_count FROM dbo.customers
UNION ALL SELECT 'products',            COUNT(*) FROM dbo.products
UNION ALL SELECT 'discounts',           COUNT(*) FROM dbo.discounts
UNION ALL SELECT 'orders',              COUNT(*) FROM dbo.orders
UNION ALL SELECT 'order_items',         COUNT(*) FROM dbo.order_items
UNION ALL SELECT 'payments',            COUNT(*) FROM dbo.payments
UNION ALL SELECT 'deliveries',          COUNT(*) FROM dbo.deliveries
UNION ALL SELECT 'vw_FactOrders',       COUNT(*) FROM dbo.vw_FactOrders
UNION ALL SELECT 'vw_FactOrderItems',   COUNT(*) FROM dbo.vw_FactOrderItems
UNION ALL SELECT 'vw_CustomerFeatures', COUNT(*) FROM dbo.vw_CustomerFeatures
UNION ALL SELECT 'vw_ProductFeatures',  COUNT(*) FROM dbo.vw_ProductFeatures;
GO

/* 2. Comprehensive PASS / FAIL Audit Checklist */
WITH checks AS (
    -- Primary key uniqueness checks
    SELECT 'PK_unique_customers' AS check_name,
           COUNT(*) - COUNT(DISTINCT customer_id) AS issue_count
    FROM dbo.customers
    UNION ALL
    SELECT 'PK_unique_products',
           COUNT(*) - COUNT(DISTINCT product_id)
    FROM dbo.products
    UNION ALL
    SELECT 'PK_unique_discounts',
           COUNT(*) - COUNT(DISTINCT discount_id)
    FROM dbo.discounts
    UNION ALL
    SELECT 'PK_unique_orders',
           COUNT(*) - COUNT(DISTINCT order_id)
    FROM dbo.orders
    UNION ALL
    SELECT 'PK_unique_order_items',
           COUNT(*) - COUNT(DISTINCT order_item_id)
    FROM dbo.order_items
    UNION ALL
    SELECT 'PK_unique_payments',
           COUNT(*) - COUNT(DISTINCT payment_id)
    FROM dbo.payments
    UNION ALL
    SELECT 'PK_unique_deliveries',
           COUNT(*) - COUNT(DISTINCT delivery_id)
    FROM dbo.deliveries

    -- Foreign key & 1:1 coverage checks
    UNION ALL
    SELECT 'FK_orders_missing_customer',
           COUNT(*)
    FROM dbo.orders o
    LEFT JOIN dbo.customers c ON o.customer_id = c.customer_id
    WHERE c.customer_id IS NULL
    UNION ALL
    SELECT 'FK_orders_missing_discount',
           COUNT(*)
    FROM dbo.orders o
    LEFT JOIN dbo.discounts d ON o.discount_id = d.discount_id
    WHERE d.discount_id IS NULL
    UNION ALL
    SELECT 'FK_items_missing_order_or_product',
           COUNT(*)
    FROM dbo.order_items oi
    LEFT JOIN dbo.orders o ON oi.order_id = o.order_id
    LEFT JOIN dbo.products p ON oi.product_id = p.product_id
    WHERE o.order_id IS NULL OR p.product_id IS NULL
    UNION ALL
    SELECT 'Orders_without_items',
           COUNT(*)
    FROM dbo.orders o
    LEFT JOIN dbo.order_items oi ON o.order_id = oi.order_id
    WHERE oi.order_item_id IS NULL
    UNION ALL
    SELECT 'Orders_without_payment',
           COUNT(*)
    FROM dbo.orders o
    LEFT JOIN dbo.payments p ON o.order_id = p.order_id
    WHERE p.payment_id IS NULL
    UNION ALL
    SELECT 'Orders_without_delivery',
           COUNT(*)
    FROM dbo.orders o
    LEFT JOIN dbo.deliveries d ON o.order_id = d.order_id
    WHERE d.delivery_id IS NULL

    -- Numerical & domain validity checks
    UNION ALL
    SELECT 'Invalid_quantity_or_prices',
           COUNT(*)
    FROM dbo.order_items
    WHERE quantity <= 0 OR unit_price <= 0 OR unit_cost <= 0
    UNION ALL
    SELECT 'Cancelled_with_non_null_delivery_minutes',
           COUNT(*)
    FROM dbo.deliveries
    WHERE delivery_status = 'Cancelled' AND (delivery_minutes IS NOT NULL OR delay_minutes IS NOT NULL)
    UNION ALL
    SELECT 'Non_cancelled_with_null_delivery_minutes',
           COUNT(*)
    FROM dbo.deliveries
    WHERE delivery_status <> 'Cancelled' AND (delivery_minutes IS NULL OR delay_minutes IS NULL)

    -- Financial reconciliation checks
    UNION ALL
    SELECT 'Order_vs_items_gross_mismatch',
           COUNT(*)
    FROM dbo.orders o
    INNER JOIN (
        SELECT order_id, SUM(gross_sales) AS sum_gross
        FROM dbo.order_items
        GROUP BY order_id
    ) x ON o.order_id = x.order_id
    WHERE ABS(o.gross_amount - x.sum_gross) > 0.01
    UNION ALL
    SELECT 'Order_vs_items_discount_mismatch',
           COUNT(*)
    FROM dbo.orders o
    INNER JOIN (
        SELECT order_id, SUM(discount_allocated) AS sum_disc
        FROM dbo.order_items
        GROUP BY order_id
    ) x ON o.order_id = x.order_id
    WHERE ABS(o.discount_amount - x.sum_disc) > 0.01
    UNION ALL
    SELECT 'Order_vs_items_net_sales_mismatch',
           COUNT(*)
    FROM dbo.orders o
    INNER JOIN (
        SELECT order_id, SUM(net_sales) AS sum_net
        FROM dbo.order_items
        GROUP BY order_id
    ) x ON o.order_id = x.order_id
    WHERE ABS(o.net_merchandise_sales - x.sum_net) > 0.01
    UNION ALL
    SELECT 'Order_vs_payment_amount_mismatch',
           COUNT(*)
    FROM dbo.orders o
    INNER JOIN dbo.payments p ON o.order_id = p.order_id
    WHERE ABS(o.total_amount - p.payment_amount) > 0.01
    UNION ALL
    SELECT 'View_grain_orders_row_mismatch',
           ABS((SELECT COUNT(*) FROM dbo.vw_FactOrders) - (SELECT COUNT(*) FROM dbo.orders))
    UNION ALL
    SELECT 'View_grain_items_row_mismatch',
           ABS((SELECT COUNT(*) FROM dbo.vw_FactOrderItems) - (SELECT COUNT(*) FROM dbo.order_items))
    UNION ALL
    SELECT 'Delivered_revenue_cross_view_mismatch',
           CASE
               WHEN ABS(
                   (SELECT SUM(net_merchandise_sales) FROM dbo.vw_FactOrders WHERE order_status = 'Delivered')
                   - (SELECT SUM(net_sales) FROM dbo.vw_FactOrderItems WHERE order_status = 'Delivered')
               ) > 0.01 THEN 1 ELSE 0
           END
)
SELECT
    check_name,
    issue_count,
    CASE WHEN issue_count = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM checks;
GO
