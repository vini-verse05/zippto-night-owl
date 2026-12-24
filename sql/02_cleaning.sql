-- 1. Standardise time (IST) and city. No rows are removed here.
CREATE OR REPLACE TABLE stg_orders AS
SELECT * EXCLUDE (city, created_at),
    city AS city_raw,
    created_at AS created_at_raw,
    strptime(replace(rtrim(created_at, 'Z'), 'T', ' '), '%Y-%m-%d %H:%M:%S')
      + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE
             ELSE INTERVAL 0 MINUTE END AS created_ist,
    CASE lower(trim(city))
        WHEN 'mumbai' THEN 'Mumbai'       WHEN 'bombay' THEN 'Mumbai'
        WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr' THEN 'Bengaluru'
        WHEN 'gurugram' THEN 'Gurugram'   WHEN 'gurgaon' THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
    END AS city
FROM raw_orders;

-- 2. One row per order_id (refund ids end in -R, so they never collide with orders)
CREATE OR REPLACE TABLE dedup_orders AS
SELECT * FROM stg_orders
QUALIFY row_number() OVER (
    PARTITION BY order_id
    ORDER BY (source_system = 'app') DESC, created_at_raw) = 1;

-- 3. Remove test orders
CREATE OR REPLACE TABLE valid_rows AS
SELECT * FROM dedup_orders WHERE NOT is_test AND customer_id <> 'C_TEST_QA';

-- 4. Refunds: one total per parent order, stored as a positive amount
CREATE OR REPLACE TABLE refunds_clean AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id,
       -sum(gmv) AS refund_amount
FROM valid_rows WHERE status = 'REFUNDED'
GROUP BY 1;

-- 5. Orders (delivered and cancelled) with derived fields
CREATE OR REPLACE TABLE orders_clean AS
SELECT o.order_id, o.customer_id, o.store_id, o.rider_id, o.city,
       o.source_system, o.status, o.created_ist,
       CAST(o.created_ist AS DATE) AS order_date,
       hour(o.created_ist) AS order_hour,
       date_diff('day', DATE '2026-08-03', CAST(o.created_ist AS DATE)) // 7 + 1 AS week_no,
       hour(o.created_ist) < 4 AS is_night,
       o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
       o.gmv, o.discount, o.delivery_fee, o.promo_code,
       coalesce(r.refund_amount, 0) AS refund_amount,
       o.promised_minutes, o.delivered_minutes,
       o.delivered_minutes <= o.promised_minutes AS on_time,
       e.experiment_group
FROM valid_rows o
LEFT JOIN refunds_clean r USING (order_id)
LEFT JOIN raw_experiment_assignment e USING (customer_id)
WHERE o.status <> 'REFUNDED';

CREATE OR REPLACE VIEW delivered_orders AS
SELECT * FROM orders_clean WHERE status = 'DELIVERED';