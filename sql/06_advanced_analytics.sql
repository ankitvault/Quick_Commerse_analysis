/* ============================================================================
   06_advanced_analytics.sql
   Advanced T-SQL Analytics for QuickCommerceDB.
   Demonstrates: CTEs, Subqueries, INNER JOIN, LEFT JOIN, GROUP BY, HAVING,
   CASE WHEN, ROW_NUMBER(), RANK(), DENSE_RANK(), LAG(), LEAD(),
   Running Totals, MoM Growth %, and Top-N Partitioned Analysis.
   ============================================================================ */

USE QuickCommerceDB;
GO

/* ----------------------------------------------------------------------------
   A1. Monthly Revenue, Cumulative Running Total, MoM Growth (LAG) & Next Month (LEAD)
   Business Value: Shows whether the business is scaling month-over-month,
   tracks cumulative YTD revenue, and flags seasonal inflection months.
   ---------------------------------------------------------------------------- */
WITH monthly_rev AS (
    SELECT
        YEAR(order_date)            AS order_year,
        order_month,
        order_month_name,
        COUNT(*)                    AS delivered_orders,
        SUM(net_merchandise_sales)  AS monthly_revenue
    FROM dbo.vw_FactOrders
    WHERE order_status = 'Delivered'
    GROUP BY YEAR(order_date), order_month, order_month_name
)
SELECT
    order_year,
    order_month,
    order_month_name,
    delivered_orders,
    monthly_revenue,
    SUM(monthly_revenue) OVER (ORDER BY order_year, order_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_ytd_revenue,
    LAG(monthly_revenue) OVER (ORDER BY order_year, order_month)  AS prev_month_revenue,
    LEAD(monthly_revenue) OVER (ORDER BY order_year, order_month) AS next_month_revenue,
    CAST(ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY order_year, order_month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY order_year, order_month), 0),
        2
    ) AS DECIMAL(6, 2)) AS mom_growth_pct
FROM monthly_rev
ORDER BY order_year, order_month;
GO

/* ----------------------------------------------------------------------------
   A2. Top 3 Profitable Products per Category (ROW_NUMBER, RANK, DENSE_RANK)
   Business Value: Identifies hero SKUs driving profit inside every category
   so inventory replenishment prioritizes high-profit movers.
   ---------------------------------------------------------------------------- */
WITH category_sku_profit AS (
    SELECT
        category,
        product_id,
        product_name,
        delivered_units_sold,
        delivered_net_sales,
        delivered_profit,
        realized_profit_margin_pct,
        ROW_NUMBER() OVER (PARTITION BY category ORDER BY delivered_profit DESC) AS row_num,
        RANK()       OVER (PARTITION BY category ORDER BY delivered_profit DESC) AS profit_rank,
        DENSE_RANK() OVER (PARTITION BY category ORDER BY delivered_profit DESC) AS dense_profit_rank
    FROM dbo.vw_ProductFeatures
)
SELECT
    category,
    row_num,
    profit_rank,
    dense_profit_rank,
    product_id,
    product_name,
    delivered_units_sold,
    delivered_net_sales,
    delivered_profit,
    realized_profit_margin_pct
FROM category_sku_profit
WHERE row_num <= 3
ORDER BY category, row_num;
GO

/* ----------------------------------------------------------------------------
   A3. City & Payment Method Mix with High-Volume Filter (HAVING + CASE WHEN)
   Business Value: Reveals whether digital payments (UPI/Card/Wallet) vs. COD
   vary by city and highlights high-volume payment corridors (>= 500 orders).
   ---------------------------------------------------------------------------- */
SELECT
    o.city,
    p.payment_method,
    COUNT(*)                                                      AS delivered_orders,
    SUM(o.net_merchandise_sales)                                  AS delivered_revenue,
    CAST(ROUND(AVG(o.net_merchandise_sales), 2) AS DECIMAL(10, 2)) AS avg_order_value,
    CASE
        WHEN p.payment_method = 'COD' THEN 'Cash Collection'
        ELSE 'Digital Prepaid'
    END                                                           AS payment_channel_group
FROM dbo.orders o
INNER JOIN dbo.payments p ON o.order_id = p.order_id
WHERE o.order_status = 'Delivered'
GROUP BY o.city, p.payment_method
HAVING COUNT(*) >= 500
ORDER BY o.city, delivered_orders DESC;
GO

/* ----------------------------------------------------------------------------
   A4. Customer Repeat Purchase Interval (LAG on Order Date) by Segment
   Business Value: Measures customer stickiness (average days between consecutive
   delivered orders) so CRM can trigger win-back nudges before churn occurs.
   ---------------------------------------------------------------------------- */
WITH ordered_deliveries AS (
    SELECT
        o.customer_id,
        c.customer_segment,
        o.order_date,
        LAG(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_time) AS prev_order_date
    FROM dbo.orders o
    INNER JOIN dbo.customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'Delivered'
)
SELECT
    customer_segment,
    COUNT(*)                                                                  AS repeat_order_events,
    CAST(ROUND(AVG(CAST(DATEDIFF(DAY, prev_order_date, order_date) AS DECIMAL(10, 2))), 2) AS DECIMAL(8, 2))
                                                                              AS avg_days_between_orders,
    MIN(DATEDIFF(DAY, prev_order_date, order_date))                           AS min_days_gap,
    MAX(DATEDIFF(DAY, prev_order_date, order_date))                           AS max_days_gap
FROM ordered_deliveries
WHERE prev_order_date IS NOT NULL
GROUP BY customer_segment
ORDER BY avg_days_between_orders ASC;
GO

/* ----------------------------------------------------------------------------
   A5. Store-Level Operational Bottlenecks (Subquery + LEFT JOIN + HAVING + RANK)
   Business Value: Pinpoints top 15 dark stores (with >= 150 orders) suffering the
   highest delivery delay rates or cancellation rates for ops intervention.
   ---------------------------------------------------------------------------- */
WITH store_ops AS (
    SELECT
        o.store_id,
        o.city,
        COUNT(*)                                                              AS total_orders,
        SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END)         AS cancelled_orders,
        SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END)         AS delivered_orders,
        SUM(CASE WHEN d.delivery_status = 'Delayed' THEN 1 ELSE 0 END)        AS delayed_orders,
        CAST(ROUND(
            SUM(CASE WHEN d.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END), 0),
            2
        ) AS DECIMAL(5, 2))                                                   AS delay_rate_pct,
        CAST(ROUND(
            SUM(CASE WHEN o.order_status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0
            / COUNT(*),
            2
        ) AS DECIMAL(5, 2))                                                   AS cancellation_rate_pct
    FROM dbo.orders o
    LEFT JOIN dbo.deliveries d ON o.order_id = d.order_id
    GROUP BY o.store_id, o.city
    HAVING COUNT(*) >= 150
)
SELECT TOP 15
    store_id,
    city,
    total_orders,
    delivered_orders,
    delayed_orders,
    delay_rate_pct,
    cancellation_rate_pct,
    RANK() OVER (ORDER BY delay_rate_pct DESC) AS worst_delay_rank
FROM store_ops
WHERE delay_rate_pct > (
    SELECT AVG(delay_rate_pct) FROM store_ops
)
ORDER BY delay_rate_pct DESC;
GO

/* ----------------------------------------------------------------------------
   A6. Discount Dependency Cohorts & Profitability Comparison (CTE + Subquery)
   Business Value: Evaluates whether discount-heavy customers generate lower
   profit per order than organic full-price buyers.
   ---------------------------------------------------------------------------- */
WITH cust_discount_profile AS (
    SELECT
        o.customer_id,
        o.customer_segment,
        COUNT(*)                                                 AS delivered_orders,
        SUM(CASE WHEN o.discount_amount > 0 THEN 1 ELSE 0 END)   AS discounted_orders,
        SUM(oi.net_sales)                                        AS total_revenue,
        SUM(oi.profit)                                           AS total_profit,
        CAST(ROUND(
            SUM(CASE WHEN o.discount_amount > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
            2
        ) AS DECIMAL(5, 2))                                      AS discounted_order_share_pct
    FROM dbo.vw_FactOrders o
    INNER JOIN dbo.vw_FactOrderItems oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY o.customer_id, o.customer_segment
)
SELECT
    CASE
        WHEN discounted_order_share_pct = 0      THEN '0% (Pure Full-Price)'
        WHEN discounted_order_share_pct < 50.0   THEN '1-49% (Light Promo)'
        WHEN discounted_order_share_pct < 100.0  THEN '50-99% (Promo Heavy)'
        ELSE '100% (Promo Only)'
    END                                                          AS promo_dependency_tier,
    COUNT(*)                                                     AS customer_count,
    SUM(delivered_orders)                                        AS total_delivered_orders,
    SUM(total_revenue)                                           AS cohort_revenue,
    SUM(total_profit)                                            AS cohort_profit,
    CAST(ROUND(SUM(total_profit) * 100.0 / NULLIF(SUM(total_revenue), 0), 2) AS DECIMAL(6, 2)) AS cohort_margin_pct,
    CAST(ROUND(SUM(total_profit) * 1.0 / NULLIF(SUM(delivered_orders), 0), 2) AS DECIMAL(8, 2)) AS avg_profit_per_order
FROM cust_discount_profile
GROUP BY
    CASE
        WHEN discounted_order_share_pct = 0      THEN '0% (Pure Full-Price)'
        WHEN discounted_order_share_pct < 50.0   THEN '1-49% (Light Promo)'
        WHEN discounted_order_share_pct < 100.0  THEN '50-99% (Promo Heavy)'
        ELSE '100% (Promo Only)'
    END
ORDER BY cohort_margin_pct DESC;
GO
