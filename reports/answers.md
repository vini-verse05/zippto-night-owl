# Answer table

| Q | Question | Answer |
|---|---|---|
| Q1 | Delivered orders after cleaning (16 weeks) | delivered_orders: 316981 |
| Q2 | Net GMV by city since launch, ranked | rank: 1, city: Bengaluru, net_gmv: 32123771.74<br>rank: 2, city: Mumbai, net_gmv: 29164027.49<br>rank: 3, city: Gurugram, net_gmv: 17017372.66<br>rank: 4, city: Hyderabad, net_gmv: 16815852.52 |
| Q3 | Night share of orders since launch (%) | night_share_pct: 16.89 |
| Q4 | Average order value since launch | period: night, aov: 475.08<br>period: day, aov: 575.3 |
| Q5 | On-time % since launch | period: night, on_time_pct: 80.31<br>period: day, on_time_pct: 66.58 |
| Q6 | Contribution margin per order since launch | period: night, margin_per_order: -21.52<br>period: day, margin_per_order: 97.17 |
| Q7 | City with the most negative margin per night order | city: Hyderabad, margin_per_order: -52.14 |
| Q8 | Night repeat rate since launch (%) | night_customers: 8968, repeat_customers: 7687, repeat_rate_pct: 85.72 |
| Q9 | Refund rate since launch (% of GMV) | period: night, refund_rate_pct: 2.72<br>period: day, refund_rate_pct: 1.81 |
| Q10 | Duplicate order rows removed | duplicates_removed: 3702 |
| Q11 | Raw rows with UTC timestamps | utc_rows: 102224 |
| Q12 | Night orders per assigned user since launch, and lift | experiment_group: control, users: 20902, night_orders: 13589, night_orders_per_user: 0.6501, lift_vs_control_pct: 0.0<br>experiment_group: free_delivery, users: 21098, night_orders: 15754, night_orders_per_user: 0.7467, lift_vs_control_pct: 14.85 |

## Queries

### Q1: Delivered orders after cleaning (16 weeks)

```sql
SELECT count(*) AS delivered_orders FROM delivered_orders;
```

### Q2: Net GMV by city since launch, ranked

```sql
SELECT rank() OVER (ORDER BY sum(gmv - refund_amount) DESC) AS rank, city,
       round(sum(gmv - refund_amount), 2) AS net_gmv
FROM delivered_orders WHERE since_launch GROUP BY city ORDER BY rank;
```

### Q3: Night share of orders since launch (%)

```sql
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct
FROM delivered_orders WHERE since_launch;
```

### Q4: Average order value since launch

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(avg(gmv), 2) AS aov
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

### Q5: On-time % since launch

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100.0 * avg(on_time::INT), 2) AS on_time_pct
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

### Q6: Contribution margin per order since launch

```sql
SELECT CASE WHEN hour_band = '00-04 Night' THEN 'night' ELSE 'day' END AS period,
       round(sum(net_revenue - rider - packaging - store_cost) / sum(orders), 2) AS margin_per_order
FROM margin_city_band GROUP BY 1 ORDER BY 1 DESC;
```

### Q7: City with the most negative margin per night order

```sql
SELECT city,
       round(sum(net_revenue - rider - packaging - store_cost) / sum(orders), 2) AS margin_per_order
FROM margin_city_band WHERE hour_band = '00-04 Night'
GROUP BY city ORDER BY margin_per_order LIMIT 1;
```

### Q8: Night repeat rate since launch (%)

```sql
WITH c AS (
    SELECT customer_id, count(*) AS n FROM delivered_orders
    WHERE since_launch AND is_night GROUP BY customer_id)
SELECT count(*) AS night_customers,
       count(*) FILTER (WHERE n >= 2) AS repeat_customers,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;
```

### Q9: Refund rate since launch (% of GMV)

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct
FROM delivered_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

### Q10: Duplicate order rows removed

```sql
SELECT (SELECT count(*) FROM stg_orders) - (SELECT count(*) FROM dedup_orders) AS duplicates_removed;
```

### Q11: Raw rows with UTC timestamps

```sql
SELECT count(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

### Q12: Night orders per assigned user since launch, and lift

```sql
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
```
