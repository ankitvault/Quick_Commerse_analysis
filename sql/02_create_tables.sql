/* ============================================================================
   02_create_tables.sql
   Creates the seven normalized relational tables in QuickCommerceDB:
     1. dbo.customers
     2. dbo.products
     3. dbo.discounts
     4. dbo.orders
     5. dbo.order_items
     6. dbo.payments    (1:1 with orders via UNIQUE order_id)
     7. dbo.deliveries  (1:1 with orders via UNIQUE order_id)

   Includes Primary Keys, Foreign Keys, Unique & Check Constraints,
   DECIMAL precision for all monetary fields (never FLOAT), and indexes.
   Safe to rerun: skips existing tables and indexes without dropping data.
   ============================================================================ */

USE QuickCommerceDB;
GO

/* 1. CUSTOMERS */
IF OBJECT_ID(N'dbo.customers', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.customers (
        customer_id      VARCHAR(20) NOT NULL,
        customer_segment VARCHAR(20) NOT NULL,
        primary_city     VARCHAR(50) NOT NULL,
        first_order_date DATE        NOT NULL,
        CONSTRAINT PK_customers PRIMARY KEY (customer_id),
        CONSTRAINT CK_customers_segment CHECK (customer_segment IN ('New', 'Regular', 'Premium'))
    );
END;
GO

/* 2. PRODUCTS */
IF OBJECT_ID(N'dbo.products', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.products (
        product_id         VARCHAR(20)    NOT NULL,
        product_name       VARCHAR(150)   NOT NULL,
        brand              VARCHAR(60)    NOT NULL,
        category           VARCHAR(80)    NOT NULL,
        sub_category       VARCHAR(80)    NOT NULL,
        mrp                DECIMAL(10, 2) NOT NULL,
        unit_cost_price    DECIMAL(10, 2) NOT NULL,
        unit_selling_price DECIMAL(10, 2) NOT NULL,
        CONSTRAINT PK_products PRIMARY KEY (product_id),
        CONSTRAINT CK_products_mrp CHECK (mrp > 0),
        CONSTRAINT CK_products_cost CHECK (unit_cost_price > 0),
        CONSTRAINT CK_products_price CHECK (unit_selling_price > 0),
        CONSTRAINT CK_products_mrp_ge_price CHECK (mrp >= unit_selling_price)
    );
END;
GO

/* 3. DISCOUNTS */
IF OBJECT_ID(N'dbo.discounts', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.discounts (
        discount_id    VARCHAR(20)    NOT NULL,
        coupon_code    VARCHAR(30)    NOT NULL,
        discount_type  VARCHAR(30)    NOT NULL,
        discount_value DECIMAL(10, 2) NOT NULL,
        campaign_name  VARCHAR(100)   NOT NULL,
        start_date     DATE           NOT NULL,
        end_date       DATE           NOT NULL,
        CONSTRAINT PK_discounts PRIMARY KEY (discount_id),
        CONSTRAINT UQ_discounts_coupon_code UNIQUE (coupon_code),
        CONSTRAINT CK_discounts_value CHECK (discount_value >= 0),
        CONSTRAINT CK_discounts_dates CHECK (end_date >= start_date)
    );
END;
GO

/* 4. ORDERS */
IF OBJECT_ID(N'dbo.orders', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.orders (
        order_id              VARCHAR(30)    NOT NULL,
        customer_id           VARCHAR(20)    NOT NULL,
        order_datetime        DATETIME2(0)   NOT NULL,
        order_date            DATE           NOT NULL,
        order_time            TIME(0)        NOT NULL,
        city                  VARCHAR(50)    NOT NULL,
        store_id              VARCHAR(30)    NOT NULL,
        discount_id           VARCHAR(20)    NOT NULL,
        coupon_code           VARCHAR(30)    NOT NULL,
        order_channel         VARCHAR(30)    NOT NULL,
        order_status          VARCHAR(20)    NOT NULL,
        total_quantity        INT            NOT NULL,
        gross_amount          DECIMAL(12, 2) NOT NULL,
        discount_amount       DECIMAL(12, 2) NOT NULL,
        net_merchandise_sales DECIMAL(12, 2) NOT NULL,
        delivery_fee          DECIMAL(10, 2) NOT NULL,
        surge_fee             DECIMAL(10, 2) NOT NULL,
        packaging_fee         DECIMAL(10, 2) NOT NULL,
        tax_amount            DECIMAL(10, 2) NOT NULL,
        total_amount          DECIMAL(12, 2) NOT NULL,
        customer_rating       DECIMAL(3, 1)  NULL,
        CONSTRAINT PK_orders PRIMARY KEY (order_id),
        CONSTRAINT FK_orders_customers FOREIGN KEY (customer_id) REFERENCES dbo.customers(customer_id),
        CONSTRAINT FK_orders_discounts FOREIGN KEY (discount_id) REFERENCES dbo.discounts(discount_id),
        CONSTRAINT CK_orders_status CHECK (order_status IN ('Delivered', 'Cancelled', 'Returned')),
        CONSTRAINT CK_orders_qty CHECK (total_quantity > 0),
        CONSTRAINT CK_orders_amounts CHECK (
            gross_amount >= 0 AND discount_amount >= 0 AND net_merchandise_sales >= 0
            AND delivery_fee >= 0 AND surge_fee >= 0 AND packaging_fee >= 0
            AND tax_amount >= 0 AND total_amount >= 0
        ),
        CONSTRAINT CK_orders_rating CHECK (
            customer_rating IS NULL OR (customer_rating >= 1.0 AND customer_rating <= 5.0)
        )
    );
END;
GO

/* 5. ORDER ITEMS */
IF OBJECT_ID(N'dbo.order_items', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.order_items (
        order_item_id      VARCHAR(30)    NOT NULL,
        order_id           VARCHAR(30)    NOT NULL,
        product_id         VARCHAR(20)    NOT NULL,
        quantity           INT            NOT NULL,
        unit_price         DECIMAL(10, 2) NOT NULL,
        unit_cost          DECIMAL(10, 2) NOT NULL,
        gross_sales        DECIMAL(12, 2) NOT NULL,
        discount_allocated DECIMAL(12, 2) NOT NULL,
        net_sales          DECIMAL(12, 2) NOT NULL,
        cost_amount        DECIMAL(12, 2) NOT NULL,
        profit             DECIMAL(12, 2) NOT NULL,
        inventory_stock    INT            NOT NULL,
        wastage_quantity   INT            NOT NULL,
        CONSTRAINT PK_order_items PRIMARY KEY (order_item_id),
        CONSTRAINT FK_order_items_orders FOREIGN KEY (order_id) REFERENCES dbo.orders(order_id),
        CONSTRAINT FK_order_items_products FOREIGN KEY (product_id) REFERENCES dbo.products(product_id),
        CONSTRAINT CK_order_items_qty CHECK (quantity > 0),
        CONSTRAINT CK_order_items_prices CHECK (unit_price > 0 AND unit_cost > 0),
        CONSTRAINT CK_order_items_sales CHECK (
            gross_sales >= 0 AND discount_allocated >= 0 AND net_sales >= 0 AND cost_amount >= 0
        ),
        CONSTRAINT CK_order_items_stock CHECK (inventory_stock >= 0 AND wastage_quantity >= 0)
    );
END;
GO

/* 6. PAYMENTS (1:1 with Orders via UQ_payments_order_id) */
IF OBJECT_ID(N'dbo.payments', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.payments (
        payment_id           VARCHAR(30)    NOT NULL,
        order_id             VARCHAR(30)    NOT NULL,
        payment_method       VARCHAR(30)    NOT NULL,
        payment_status       VARCHAR(20)    NOT NULL,
        payment_amount       DECIMAL(12, 2) NOT NULL,
        transaction_datetime DATETIME2(0)   NOT NULL,
        CONSTRAINT PK_payments PRIMARY KEY (payment_id),
        CONSTRAINT UQ_payments_order_id UNIQUE (order_id),
        CONSTRAINT FK_payments_orders FOREIGN KEY (order_id) REFERENCES dbo.orders(order_id),
        CONSTRAINT CK_payments_status CHECK (payment_status IN ('Success', 'Failed', 'Refunded')),
        CONSTRAINT CK_payments_amount CHECK (payment_amount >= 0)
    );
END;
GO

/* 7. DELIVERIES (1:1 with Orders via UQ_deliveries_order_id) */
IF OBJECT_ID(N'dbo.deliveries', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.deliveries (
        delivery_id               VARCHAR(30)   NOT NULL,
        order_id                  VARCHAR(30)   NOT NULL,
        delivery_partner_id       VARCHAR(20)   NOT NULL,
        delivery_distance_km      DECIMAL(6, 2) NOT NULL,
        promised_delivery_minutes INT           NOT NULL,
        delivery_minutes          INT           NULL,
        delivery_status           VARCHAR(20)   NOT NULL,
        order_hour                TINYINT       NOT NULL,
        delay_minutes             INT           NULL,
        delivery_rating           DECIMAL(3, 1) NULL,
        CONSTRAINT PK_deliveries PRIMARY KEY (delivery_id),
        CONSTRAINT UQ_deliveries_order_id UNIQUE (order_id),
        CONSTRAINT FK_deliveries_orders FOREIGN KEY (order_id) REFERENCES dbo.orders(order_id),
        CONSTRAINT CK_deliveries_status CHECK (delivery_status IN ('On Time', 'Delayed', 'Cancelled')),
        CONSTRAINT CK_deliveries_distance CHECK (delivery_distance_km >= 0),
        CONSTRAINT CK_deliveries_promised CHECK (promised_delivery_minutes > 0),
        CONSTRAINT CK_deliveries_actual CHECK (delivery_minutes IS NULL OR delivery_minutes > 0),
        CONSTRAINT CK_deliveries_hour CHECK (order_hour <= 23),
        CONSTRAINT CK_deliveries_delay CHECK (delay_minutes IS NULL OR delay_minutes >= 0),
        CONSTRAINT CK_deliveries_rating CHECK (
            delivery_rating IS NULL OR (delivery_rating >= 1.0 AND delivery_rating <= 5.0)
        )
    );
END;
GO

/* ANALYTICAL & FOREIGN-KEY INDEXES */
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_orders_customer_id' AND object_id = OBJECT_ID(N'dbo.orders'))
    CREATE INDEX IX_orders_customer_id ON dbo.orders(customer_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_orders_discount_id' AND object_id = OBJECT_ID(N'dbo.orders'))
    CREATE INDEX IX_orders_discount_id ON dbo.orders(discount_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_orders_date_city_status' AND object_id = OBJECT_ID(N'dbo.orders'))
    CREATE INDEX IX_orders_date_city_status ON dbo.orders(order_date, city, order_status);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_order_items_order_id' AND object_id = OBJECT_ID(N'dbo.order_items'))
    CREATE INDEX IX_order_items_order_id ON dbo.order_items(order_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_order_items_product_id' AND object_id = OBJECT_ID(N'dbo.order_items'))
    CREATE INDEX IX_order_items_product_id ON dbo.order_items(product_id);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_payments_method_status' AND object_id = OBJECT_ID(N'dbo.payments'))
    CREATE INDEX IX_payments_method_status ON dbo.payments(payment_method, payment_status);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_deliveries_status_hour' AND object_id = OBJECT_ID(N'dbo.deliveries'))
    CREATE INDEX IX_deliveries_status_hour ON dbo.deliveries(delivery_status, order_hour);
GO
