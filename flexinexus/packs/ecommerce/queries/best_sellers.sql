-- Best Sellers Analysis
-- Identifies top-selling products over a specified period
-- Pack: E-commerce
-- Version: 1.0

SELECT
    p.product_id,
    p.title AS product_name,
    p.brand,
    p.category,
    p.price,
    SUM(oi.quantity) AS total_units_sold,
    COUNT(DISTINCT o.order_id) AS num_orders,
    SUM(oi.quantity * oi.price) AS total_revenue,
    AVG(p.rating) AS avg_rating,
    p.review_count
FROM
    products p
    INNER JOIN order_items oi ON p.product_id = oi.product_id
    INNER JOIN orders o ON oi.order_id = o.order_id
WHERE
    o.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
    AND o.status = 'completed'
GROUP BY
    p.product_id, p.title, p.brand, p.category, p.price, p.rating, p.review_count
HAVING
    total_units_sold > 0
ORDER BY
    total_units_sold DESC,
    total_revenue DESC
LIMIT 100;

-- Insights:
-- - Identifies products driving most sales volume
-- - Useful for inventory planning and marketing campaigns
-- - Can be adjusted for different time periods
-- - Revenue calculation accounts for actual order prices (discounts, etc.)
