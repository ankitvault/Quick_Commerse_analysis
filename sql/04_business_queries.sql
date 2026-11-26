/* ============================================================================
   04_business_queries.sql
   24 Core Business Analytics Queries on QuickCommerceDB.
   Financial Policy:
     - Delivered Revenue = Net merchandise sales after allocated discounts on
       Delivered orders (excluding delivery, surge, packaging fees, and tax).
     - Cancelled orders are retained for operational & cancellation analysis.
   ============================================================================ */

USE QuickCommerceDB;
GO

/* Q1. Total Delivered Revenue */
SELECT
    SUM(net_sales) AS total_delivered_revenue
FROM dbo.vw_FactOrderItems
WHERE order_status = 'Delivered';
GO

/* Q2. Total Delivered Orders (and Order Status Breakdown) */
SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    CAST(ROUND(SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS DECIMAL(5, 2)) AS cancellation_rate_pct
FROM dbo.vw_FactOrders;
GO

/* Q3. Average Order Value (AOV — Delivered Orders) */
SELECT
    CAST(ROUND(AVG(net_merchandise_sales), 2) AS DECIMAL(10, 2)) AS avg_order_value_net,
    CAST(ROUND(AVG(total_amount), 2) AS DECIMAL(10, 2))          AS avg_total_billed_value
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered';
GO

/* Q4. Revenue by City (Delivered Orders) */
SELECT
    city,
    COUNT(*)                                                       AS delivered_orders,
    SUM(net_merchandise_sales)                                     AS delivered_revenue,
    CAST(ROUND(AVG(net_merchandise_sales), 2) AS DECIMAL(10, 2))   AS avg_order_value,
    CAST(ROUND(SUM(net_merchandise_sales) * 100.0 / SUM(SUM(net_merchandise_sales)) OVER (), 2) AS DECIMAL(5, 2)) AS revenue_share_pct
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered'
GROUP BY city
ORDER BY delivered_revenue DESC;
GO

/* Q5. Revenue by Month (Delivered Orders) */
SELECT
    YEAR(order_date)                                               AS order_year,
    order_month,
    order_month_name,
    COUNT(*)                                                       AS delivered_orders,
    SUM(net_merchandise_sales)                                     AS delivered_revenue,
    CAST(ROUND(AVG(net_merchandise_sales), 2) AS DECIMAL(10, 2))   AS avg_order_value
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered'
GROUP BY YEAR(order_date), order_month, order_month_name
ORDER BY order_year, order_month;
GO

/* Q6. Revenue by Product Category (Delivered Orders) */
SELECT
    category,
    COUNT(DISTINCT order_id)                                       AS delivered_orders,
    SUM(quantity)                                                  AS units_sold,
    SUM(net_sales)                                                 AS delivered_revenue,
    CAST(ROUND(SUM(net_sales) * 100.0 / SUM(SUM(net_sales)) OVER (), 2) AS DECIMAL(5, 2)) AS revenue_share_pct
FROM dbo.vw_FactOrderItems
WHERE order_status = 'Delivered'
GROUP BY category
ORDER BY delivered_revenue DESC;
GO

/* Q7. Most Profitable Products (Top 10 by Delivered Profit) */
SELECT TOP 10
    product_id,
    product_name,
    category,
    delivered_units_sold,
    delivered_net_sales,
    delivered_profit,
    realized_profit_margin_pct
FROM dbo.vw_ProductFeatures
ORDER BY delivered_profit DESC;
GO

/* Q8. Least Profitable Products (Bottom 10 by Delivered Profit) */
SELECT TOP 10
    product_id,
    product_name,
    category,
    delivered_units_sold,
    delivered_net_sales,
    delivered_profit,
    realized_profit_margin_pct
FROM dbo.vw_ProductFeatures
ORDER BY delivered_profit ASC;
GO

/* Q9. Profit Margin by Category (Delivered Orders) */
SELECT
    category,
    SUM(net_sales)                                                 AS delivered_revenue,
    SUM(cost_amount)                                               AS total_cost,
    SUM(profit)                                                    AS total_profit,
    CAST(ROUND(SUM(profit) * 100.0 / NULLIF(SUM(net_sales), 0), 2) AS DECIMAL(6, 2)) AS profit_margin_pct
FROM dbo.vw_FactOrderItems
WHERE order_status = 'Delivered'
GROUP BY category
ORDER BY profit_margin_pct DESC;
GO

/* Q10. Discount Campaign Performance (Revenue, Orders, Profit & Margin) */
SELECT
    d.discount_id,
    d.coupon_code,
    d.campaign_name,
    d.discount_type,
    COUNT(o.order_id)                                              AS total_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END)  AS delivered_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.net_sales ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.profit ELSE 0 END)    AS delivered_profit,
    CAST(ROUND(
        SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.profit ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.net_sales ELSE 0 END), 0),
        2
    ) AS DECIMAL(6, 2))                                            AS profit_margin_pct
FROM dbo.discounts d
LEFT JOIN dbo.orders      o  ON d.discount_id = o.discount_id
LEFT JOIN dbo.order_items oi ON o.order_id    = oi.order_id
GROUP BY d.discount_id, d.coupon_code, d.campaign_name, d.discount_type
ORDER BY delivered_revenue DESC;
GO

/* Q11. Discount Amount by Campaign (Delivered Orders) */
SELECT
    d.discount_id,
    d.coupon_code,
    d.campaign_name,
    COUNT(*)                                                       AS delivered_orders,
    SUM(o.gross_amount)                                            AS gross_merchandise,
    SUM(o.discount_amount)                                         AS total_discount_given,
    CAST(ROUND(AVG(o.discount_amount), 2) AS DECIMAL(10, 2))       AS avg_discount_per_order,
    CAST(ROUND(SUM(o.discount_amount) * 100.0 / NULLIF(SUM(o.gross_amount), 0), 2) AS DECIMAL(6, 2)) AS effective_discount_pct
FROM dbo.discounts d
INNER JOIN dbo.orders o ON d.discount_id = o.discount_id
WHERE o.order_status = 'Delivered'
GROUP BY d.discount_id, d.coupon_code, d.campaign_name
ORDER BY total_discount_given DESC;
GO

/* Q12. Revenue by Payment Method (Delivered Orders) */
SELECT
    payment_method,
    COUNT(*)                                                       AS delivered_orders,
    SUM(net_merchandise_sales)                                     AS delivered_revenue,
    SUM(total_amount)                                              AS total_billed_amount,
    CAST(ROUND(AVG(net_merchandise_sales), 2) AS DECIMAL(10, 2))   AS avg_order_value
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered'
GROUP BY payment_method
ORDER BY delivered_revenue DESC;
GO

/* Q13. Orders by Payment Method & Payment Status (All Orders) */
SELECT
    payment_method,
    COUNT(*)                                                       AS total_orders,
    SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END)    AS success_orders,
    SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END)     AS failed_orders,
    SUM(CASE WHEN payment_status = 'Refunded' THEN 1 ELSE 0 END)   AS refunded_orders,
    CAST(ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS DECIMAL(5, 2)) AS order_share_pct
FROM dbo.vw_FactOrders
GROUP BY payment_method
ORDER BY total_orders DESC;
GO

/* Q14. Repeat Customers & Repeat Customer Rate */
SELECT
    COUNT(*)                                                       AS total_customers,
    SUM(CASE WHEN delivered_orders >= 1 THEN 1 ELSE 0 END)         AS active_delivered_customers,
    SUM(is_repeat_delivered_customer)                              AS repeat_delivered_customers,
    CAST(ROUND(
        SUM(is_repeat_delivered_customer) * 100.0
        / NULLIF(SUM(CASE WHEN delivered_orders >= 1 THEN 1 ELSE 0 END), 0),
        2
    ) AS DECIMAL(5, 2))                                            AS repeat_customer_rate_pct
FROM dbo.vw_CustomerFeatures;
GO

/* Q15. Top 10 Customers by Delivered Revenue */
SELECT TOP 10
    customer_id,
    customer_segment,
    primary_city,
    delivered_orders,
    delivered_units,
    delivered_revenue,
    avg_delivered_order_value
FROM dbo.vw_CustomerFeatures
ORDER BY delivered_revenue DESC;
GO

/* Q16. Customer Purchase Frequency Distribution (Delivered Orders per Customer) */
SELECT
    delivered_orders                                               AS delivered_order_count,
    COUNT(*)                                                       AS customer_count,
    SUM(delivered_revenue)                                         AS segment_revenue,
    CAST(ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS DECIMAL(5, 2)) AS customer_share_pct
FROM dbo.vw_CustomerFeatures
GROUP BY delivered_orders
ORDER BY delivered_order_count ASC;
GO

/* Q17. Average Delivery Time (Delivered Orders) */
SELECT
    COUNT(*)                                                       AS delivered_orders,
    CAST(ROUND(AVG(CAST(promised_delivery_minutes AS DECIMAL(10, 2))), 2) AS DECIMAL(6, 2)) AS avg_promised_minutes,
    CAST(ROUND(AVG(CAST(delivery_minutes AS DECIMAL(10, 2))), 2) AS DECIMAL(6, 2))          AS avg_actual_minutes,
    CAST(ROUND(AVG(CAST(delay_minutes AS DECIMAL(10, 2))), 2) AS DECIMAL(6, 2))             AS avg_delay_minutes
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered';
GO

/* Q18. On-Time Delivery Percentage (Delivered Orders) */
SELECT
    delivery_status,
    COUNT(*)                                                       AS order_count,
    CAST(ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS DECIMAL(5, 2)) AS pct_of_delivered
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered'
GROUP BY delivery_status
ORDER BY order_count DESC;
GO

/* Q19. Delivery Delay Performance by City */
SELECT
    city,
    COUNT(*)                                                       AS delivered_orders,
    SUM(is_delayed)                                                AS delayed_orders,
    CAST(ROUND(SUM(CASE WHEN delivery_status = 'On Time' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS DECIMAL(5, 2)) AS on_time_rate_pct,
    CAST(ROUND(AVG(CAST(delivery_minutes AS DECIMAL(10, 2))), 2) AS DECIMAL(6, 2)) AS avg_delivery_minutes,
    CAST(ROUND(AVG(CAST(delay_minutes AS DECIMAL(10, 2))), 2) AS DECIMAL(6, 2))    AS avg_delay_minutes
FROM dbo.vw_FactOrders
WHERE order_status = 'Delivered'
GROUP BY city
ORDER BY on_time_rate_pct ASC;
GO

/* Q20. Demand & Delivery Performance by Hour */
SELECT
    order_hour,
    COUNT(*)                                                       AS total_orders,
    SUM(is_delivered)                                              AS delivered_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN net_merchandise_sales ELSE 0 END) AS delivered_revenue,
    CAST(ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN CAST(delivery_minutes AS DECIMAL(10, 2)) END), 2) AS DECIMAL(6, 2)) AS avg_delivery_minutes,
    CAST(ROUND(
        SUM(CASE WHEN delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_delivered), 0),
        2
    ) AS DECIMAL(5, 2))                                            AS delay_rate_pct
FROM dbo.vw_FactOrders
GROUP BY order_hour
ORDER BY order_hour;
GO

/* Q21. Weekday vs Weekend Demand */
SELECT
    CASE WHEN is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END     AS day_type,
    COUNT(*)                                                       AS total_orders,
    SUM(is_delivered)                                              AS delivered_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN net_merchandise_sales ELSE 0 END) AS delivered_revenue,
    CAST(ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN net_merchandise_sales END), 2) AS DECIMAL(10, 2)) AS avg_order_value
FROM dbo.vw_FactOrders
GROUP BY is_weekend
ORDER BY is_weekend;
GO

/* Q22. Top 10 Selling Products by Quantity Sold (Delivered Orders) */
SELECT TOP 10
    product_id,
    product_name,
    category,
    delivered_units_sold,
    delivered_orders,
    delivered_net_sales,
    delivered_profit
FROM dbo.vw_ProductFeatures
ORDER BY delivered_units_sold DESC;
GO

/* Q23. Overall Revenue and Profit Comparison (Delivered Orders) */
SELECT
    SUM(gross_sales)                                               AS delivered_gross_merchandise,
    SUM(discount_allocated)                                        AS delivered_discount_amount,
    SUM(net_sales)                                                 AS delivered_net_revenue,
    SUM(cost_amount)                                               AS delivered_cost_amount,
    SUM(profit)                                                    AS delivered_profit,
    CAST(ROUND(SUM(profit) * 100.0 / NULLIF(SUM(net_sales), 0), 2) AS DECIMAL(6, 2)) AS profit_margin_pct
FROM dbo.vw_FactOrderItems
WHERE order_status = 'Delivered';
GO

/* Q24. Customer Segment Profitability (Delivered Orders) */
SELECT
    o.customer_segment,
    COUNT(DISTINCT o.customer_id)                                  AS active_customers,
    COUNT(*)                                                       AS delivered_orders,
    SUM(oi.net_sales)                                              AS delivered_revenue,
    SUM(oi.profit)                                                 AS delivered_profit,
    CAST(ROUND(SUM(oi.profit) * 100.0 / NULLIF(SUM(oi.net_sales), 0), 2) AS DECIMAL(6, 2)) AS profit_margin_pct,
    CAST(ROUND(AVG(o.net_merchandise_sales), 2) AS DECIMAL(10, 2)) AS avg_order_value
FROM dbo.vw_FactOrders o
INNER JOIN dbo.vw_FactOrderItems oi ON o.order_id = oi.order_id
WHERE o.order_status = 'Delivered'
GROUP BY o.customer_segment
ORDER BY delivered_profit DESC;
GO
