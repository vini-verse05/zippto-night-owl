-- Margin before store cost, one row per delivered order.
-- Net revenue = goods margin % x (GMV - discount) + delivery fee (cost_sheet.json)
CREATE OR REPLACE TABLE order_economics AS
SELECT o.*,
    CASE WHEN order_hour < 4  THEN '00-04 Night'
         WHEN order_hour < 6  THEN '04-06 Early'
         WHEN order_hour < 12 THEN '06-12 Morning'
         WHEN order_hour < 17 THEN '12-17 Afternoon'
         WHEN order_hour < 22 THEN '17-22 Evening'
         ELSE '22-24 Late' END AS hour_band,
    k.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    r.rider_cost_per_order AS rider_cost,
    k.packaging_cost_per_order AS packaging_cost
FROM delivered_orders o
JOIN raw_cost_rider_by_hour r ON r.hour = o.order_hour
CROSS JOIN raw_cost_sheet k;

-- Every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS
WITH nights AS (
    SELECT CAST(d AS DATE) AS order_date
    FROM generate_series(DATE '2026-09-28',
        (SELECT max(order_date) FROM delivered_orders), INTERVAL 1 DAY) t(d)),
orders AS (
    SELECT store_id, order_date, count(*) AS night_orders
    FROM delivered_orders WHERE is_night AND since_launch GROUP BY ALL)
SELECT s.store_id, s.city, n.order_date,
       coalesce(o.night_orders, 0) AS night_orders,
       k.night_store_cost_per_store_per_night_inr AS store_cost
FROM raw_stores s
CROSS JOIN nights n
CROSS JOIN raw_cost_sheet k
LEFT JOIN orders o USING (store_id, order_date)
WHERE s.night_enabled;

-- Margin per order by city and hour band, since launch
CREATE OR REPLACE TABLE margin_city_band AS
WITH o AS (
    SELECT city, hour_band, count(*) AS orders,
           sum(net_revenue) AS net_revenue, sum(rider_cost) AS rider,
           sum(packaging_cost) AS packaging, sum(refund_amount) AS refunds
    FROM order_economics WHERE since_launch GROUP BY ALL),
s AS (
    SELECT city, '00-04 Night' AS hour_band, sum(store_cost) AS store_cost
    FROM store_nights GROUP BY city)
SELECT o.*, coalesce(s.store_cost, 0) AS store_cost
FROM o LEFT JOIN s USING (city, hour_band);