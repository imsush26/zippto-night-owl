-- Zippto Night Owl: SQL answer pack (DuckDB SQL)
-- Load tables:
-- cleaned_delivered_orders <- data/processed/cleaned_delivered_orders.csv
-- night_store_nights       <- data/processed/night_store_nights.csv
-- experiment_assignment    <- data/raw/experiment_assignment.csv
-- The cleaned table includes all delivered, non-test, de-duplicated orders.
-- Refunds are linked to their original delivered order and stored as positive refunded_gmv.
-- All created_ist values are local IST wall-clock timestamps.

-- Q1. Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS cleaned_delivered_orders
FROM cleaned_delivered_orders;

-- Q2. Net GMV by city since launch, ranked
SELECT city_clean AS city, SUM(net_gmv) AS net_gmv_inr
FROM cleaned_delivered_orders
WHERE since_launch
GROUP BY city_clean
ORDER BY net_gmv_inr DESC;

-- Q3. Share of orders since launch that are night orders
SELECT 100.0 * COUNT(*) FILTER (WHERE period='night') / COUNT(*) AS night_order_share_pct
FROM cleaned_delivered_orders
WHERE since_launch;

-- Q4. Average GMV / AOV for night and day since launch
SELECT period, AVG(gmv) AS average_order_value_inr
FROM cleaned_delivered_orders
WHERE since_launch
GROUP BY period;

-- Q5. On-time delivery percentage by period since launch
SELECT period,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM cleaned_delivered_orders
WHERE since_launch
GROUP BY period;

-- Q6. Contribution margin per order.
-- Night store cost includes every night-enabled store-night, even with zero orders.
WITH store_cost AS (
    SELECT SUM(night_store_cost) AS total_night_store_cost
    FROM night_store_nights
),
period_totals AS (
    SELECT period, COUNT(*) AS orders,
           SUM(net_revenue - rider_cost - packaging_cost) AS direct_contribution
    FROM cleaned_delivered_orders
    WHERE since_launch
    GROUP BY period
)
SELECT p.period,
       (p.direct_contribution -
          CASE WHEN p.period='night' THEN s.total_night_store_cost ELSE 0 END
       ) / p.orders AS contribution_margin_per_order_inr
FROM period_totals p CROSS JOIN store_cost s;

-- Q7. City with the most negative contribution margin per night order
WITH city_direct AS (
    SELECT city_clean AS city, COUNT(*) AS night_orders,
           SUM(net_revenue - rider_cost - packaging_cost) AS direct_contribution
    FROM cleaned_delivered_orders
    WHERE since_launch AND period='night'
    GROUP BY city_clean
),
city_cost AS (
    SELECT city, SUM(night_store_cost) AS night_store_cost
    FROM night_store_nights
    GROUP BY city
)
SELECT d.city, d.night_orders,
       COALESCE(c.night_store_cost,0) AS night_store_cost,
       (d.direct_contribution - COALESCE(c.night_store_cost,0)) / d.night_orders
          AS contribution_margin_per_night_order_inr
FROM city_direct d LEFT JOIN city_cost c USING(city)
ORDER BY contribution_margin_per_night_order_inr ASC
LIMIT 1;

-- Q8. Night repeat rate among customers with >=1 night order since launch
WITH customer_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_delivered_orders
    WHERE since_launch AND period='night'
    GROUP BY customer_id
)
SELECT 100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*) AS night_repeat_rate_pct
FROM customer_night_orders;

-- Q9. Refund rate = refunded GMV / GMV
SELECT period, 100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate_pct
FROM cleaned_delivered_orders
WHERE since_launch
GROUP BY period;

-- Q10. Duplicate raw order rows removed (count beyond first row per order_id)
SELECT SUM(row_count - 1) AS duplicate_order_rows_removed
FROM (
    SELECT order_id, COUNT(*) AS row_count
    FROM raw_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
);

-- Q11. Raw rows whose timestamp string is explicitly UTC-stamped with Z
SELECT COUNT(*) AS raw_utc_timestamp_rows
FROM raw_orders
WHERE RIGHT(created_at, 1) = 'Z';

-- Q12. Night orders per assigned user and lift
WITH night_orders_by_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_delivered_orders
    WHERE since_launch AND period='night'
    GROUP BY customer_id
),
group_rates AS (
    SELECT a.experiment_group,
           COUNT(DISTINCT a.customer_id) AS assigned_users,
           SUM(COALESCE(n.night_orders,0)) AS night_orders,
           SUM(COALESCE(n.night_orders,0))*1.0/COUNT(DISTINCT a.customer_id)
               AS night_orders_per_assigned_user
    FROM experiment_assignment a
    LEFT JOIN night_orders_by_customer n USING(customer_id)
    GROUP BY a.experiment_group
)
SELECT *,
       100.0 * (
         MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_assigned_user END) OVER()
         /
         MAX(CASE WHEN experiment_group='control' THEN night_orders_per_assigned_user END) OVER()
         - 1
       ) AS lift_pct
FROM group_rates;
