-- Q1: Delivered orders after cleaning (16 weeks)
SELECT count(*) AS delivered_orders FROM delivered_orders;

-- Q2: Net GMV by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(gmv - refund_amount) DESC) AS rank, city,
       round(sum(gmv - refund_amount), 2) AS net_gmv
FROM delivered_orders WHERE since_launch GROUP BY city ORDER BY rank;

-- Q3: Night share of orders since launch (%)
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct
FROM delivered_orders WHERE since_launch;

-- Q4: Average order value since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(avg(gmv), 2) AS aov
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- Q5: On-time % since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100.0 * avg(on_time::INT), 2) AS on_time_pct
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- Q6: Contribution margin per order since launch
SELECT CASE WHEN hour_band = '00-04 Night' THEN 'night' ELSE 'day' END AS period,
       round(sum(net_revenue - rider - packaging - store_cost) / sum(orders), 2) AS margin_per_order
FROM margin_city_band GROUP BY 1 ORDER BY 1 DESC;

-- Q7: City with the most negative margin per night order
SELECT city,
       round(sum(net_revenue - rider - packaging - store_cost) / sum(orders), 2) AS margin_per_order
FROM margin_city_band WHERE hour_band = '00-04 Night'
GROUP BY city ORDER BY margin_per_order LIMIT 1;

-- Q8: Night repeat rate since launch (%)
WITH c AS (
    SELECT customer_id, count(*) AS n FROM delivered_orders
    WHERE since_launch AND is_night GROUP BY customer_id)
SELECT count(*) AS night_customers,
       count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;

-- Q9: Refund rate since launch (% of GMV)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- Q10: Duplicate order rows removed
SELECT (SELECT count(*) FROM stg_orders) - (SELECT count(*) FROM dedup_orders) AS duplicates_removed;

-- Q11: Raw rows with UTC timestamps
SELECT count(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12: Night orders per assigned user since launch, and lift
WITH per_group AS (
    SELECT e.experiment_group, count(DISTINCT e.customer_id) AS users,
           count(o.order_id) AS night_orders,
           count(o.order_id) / count(DISTINCT e.customer_id) AS per_user
    FROM raw_experiment_assignment e
    LEFT JOIN delivered_orders o
      ON o.customer_id = e.customer_id AND o.is_night AND o.since_launch
    GROUP BY e.experiment_group)
SELECT experiment_group, users, night_orders, round(per_user, 4) AS night_orders_per_user,
       round(100 * (per_user / max(per_user) FILTER (WHERE experiment_group = 'control')
             OVER () - 1), 2) AS lift_vs_control_pct
FROM per_group ORDER BY experiment_group;