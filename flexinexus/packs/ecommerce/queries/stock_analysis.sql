-- Stock Analysis & Low Stock Alerts
-- Identifies products with low or critical stock levels
-- Pack: E-commerce
-- Version: 1.0

SELECT
    p.product_id,
    p.title AS product_name,
    p.brand,
    p.category,
    i.quantity AS current_stock,
    i.reserved_quantity,
    i.available_quantity,
    i.low_stock_threshold,
    CASE
        WHEN i.available_quantity = 0 THEN 'OUT_OF_STOCK'
        WHEN i.available_quantity <= i.low_stock_threshold THEN 'LOW_STOCK'
        WHEN i.available_quantity <= (i.low_stock_threshold * 2) THEN 'MEDIUM_STOCK'
        ELSE 'HEALTHY_STOCK'
    END AS stock_status,
    -- Sales velocity (last 30 days)
    COALESCE(sales.daily_avg_units, 0) AS avg_daily_sales,
    -- Days of stock remaining
    CASE
        WHEN COALESCE(sales.daily_avg_units, 0) > 0
        THEN FLOOR(i.available_quantity / sales.daily_avg_units)
        ELSE NULL
    END AS days_of_stock_remaining
FROM
    products p
    INNER JOIN inventory i ON p.product_id = i.product_id
    LEFT JOIN (
        SELECT
            oi.product_id,
            AVG(daily_sales.units) AS daily_avg_units
        FROM (
            SELECT
                oi.product_id,
                DATE(o.created_at) AS order_date,
                SUM(oi.quantity) AS units
            FROM
                order_items oi
                INNER JOIN orders o ON oi.order_id = o.order_id
            WHERE
                o.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
                AND o.status IN ('completed', 'processing')
            GROUP BY
                oi.product_id, DATE(o.created_at)
        ) daily_sales
        GROUP BY
            oi.product_id
    ) sales ON p.product_id = sales.product_id
WHERE
    p.status = 'active'
    AND (
        i.available_quantity <= i.low_stock_threshold
        OR (
            sales.daily_avg_units > 0
            AND (i.available_quantity / sales.daily_avg_units) < 7  -- Less than 1 week of stock
        )
    )
ORDER BY
    CASE
        WHEN i.available_quantity = 0 THEN 1
        WHEN days_of_stock_remaining IS NOT NULL AND days_of_stock_remaining < 3 THEN 2
        WHEN i.available_quantity <= i.low_stock_threshold THEN 3
        ELSE 4
    END,
    days_of_stock_remaining ASC NULLS LAST,
    sales.daily_avg_units DESC;

-- Insights:
-- - Prioritizes products by urgency (out of stock, critical, low)
-- - Calculates days of stock remaining based on sales velocity
-- - Helps prevent stockouts and optimize reordering
-- - Considers both static thresholds and dynamic sales patterns
