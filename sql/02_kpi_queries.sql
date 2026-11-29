-- KPI and analysis queries (MySQL 8.0+ ; also run on SQLite for testing)
-- Each query starts with a "-- name:" marker; src/run_sql_queries.py executes them one by one.

-- name: q01_total_production_per_machine
SELECT m.machine_name,
       SUM(p.actual_qty) AS total_output,
       SUM(p.target_qty) AS total_target,
       ROUND(100.0 * SUM(p.actual_qty) / SUM(p.target_qty), 2) AS target_attainment_pct
FROM fact_production p
JOIN dim_machines m ON m.machine_id = p.machine_id
GROUP BY m.machine_name
ORDER BY total_output DESC;

-- name: q02_defects_by_type
SELECT defect_type,
       SUM(rejected_qty) AS rejected_units,
       ROUND(100.0 * SUM(rejected_qty) / (SELECT SUM(rejected_qty) FROM fact_quality), 2) AS share_pct
FROM fact_quality
WHERE rejected_qty > 0
GROUP BY defect_type
ORDER BY rejected_units DESC;

-- name: q03_downtime_by_reason
SELECT reason,
       COUNT(*)              AS stoppages,
       SUM(downtime_minutes) AS total_minutes,
       ROUND(AVG(downtime_minutes), 1) AS avg_minutes,
       ROUND(100.0 * SUM(downtime_minutes) / (SELECT SUM(downtime_minutes) FROM fact_downtime), 2) AS share_pct
FROM fact_downtime
GROUP BY reason
ORDER BY total_minutes DESC;

-- name: q04_downtime_by_machine
SELECT m.machine_name,
       COUNT(*)              AS stoppages,
       SUM(d.downtime_minutes) AS total_minutes,
       ROUND(AVG(d.downtime_minutes), 1) AS avg_minutes
FROM fact_downtime d
JOIN dim_machines m ON m.machine_id = d.machine_id
GROUP BY m.machine_name
ORDER BY total_minutes DESC;

-- name: q05_machines_above_downtime_limit
SELECT m.machine_name, SUM(d.downtime_minutes) AS total_minutes
FROM fact_downtime d
JOIN dim_machines m ON m.machine_id = d.machine_id
GROUP BY m.machine_name
HAVING SUM(d.downtime_minutes) > 15000
ORDER BY total_minutes DESC;

-- name: q06_oee_per_machine_cte
WITH prod AS (
    SELECT machine_id,
           SUM(planned_minutes) AS planned_min,
           SUM(run_minutes)     AS run_min,
           SUM(actual_qty * ideal_cycle_sec / 60.0) AS ideal_min
    FROM fact_production GROUP BY machine_id
), qual AS (
    SELECT machine_id, SUM(good_qty) AS good_qty, SUM(inspected_qty) AS inspected_qty
    FROM fact_quality GROUP BY machine_id
), kpi AS (
    SELECT m.machine_name,
           prod.run_min * 1.0 / prod.planned_min       AS availability,
           prod.ideal_min / prod.run_min               AS performance,
           qual.good_qty * 1.0 / qual.inspected_qty    AS quality
    FROM dim_machines m
    JOIN prod ON prod.machine_id = m.machine_id
    JOIN qual ON qual.machine_id = m.machine_id
)
SELECT machine_name,
       ROUND(availability * 100, 2) AS availability_pct,
       ROUND(performance * 100, 2)  AS performance_pct,
       ROUND(quality * 100, 2)      AS quality_pct,
       ROUND(availability * performance * quality * 100, 2) AS oee_pct,
       RANK() OVER (ORDER BY availability * performance * quality DESC) AS oee_rank
FROM kpi
ORDER BY oee_rank;

-- name: q07_monthly_output_change_lag
WITH monthly AS (
    SELECT month, SUM(actual_qty) AS output, SUM(target_qty) AS target
    FROM fact_production GROUP BY month
)
SELECT month, output, target,
       ROUND(100.0 * output / target, 2) AS target_attainment_pct,
       LAG(output) OVER (ORDER BY month) AS prev_month_output,
       ROUND(100.0 * (output - LAG(output) OVER (ORDER BY month)) / LAG(output) OVER (ORDER BY month), 2) AS change_pct
FROM monthly
ORDER BY month;

-- name: q08_fpy_by_shift
SELECT shift,
       SUM(inspected_qty) AS inspected,
       SUM(rejected_qty)  AS rejected,
       ROUND(100.0 * SUM(good_qty) / SUM(inspected_qty), 2) AS fpy_pct,
       ROUND(100.0 * SUM(rejected_qty) / SUM(inspected_qty), 2) AS defect_rate_pct
FROM fact_quality
GROUP BY shift
ORDER BY shift;

-- name: q09_defect_rate_machine_shift
SELECT m.machine_name, q.shift,
       ROUND(100.0 * SUM(q.rejected_qty) / SUM(q.inspected_qty), 2) AS defect_rate_pct
FROM fact_quality q
JOIN dim_machines m ON m.machine_id = q.machine_id
GROUP BY m.machine_name, q.shift
ORDER BY defect_rate_pct DESC;

-- name: q10_machines_with_no_downtime_left_join
SELECT m.machine_name, COALESCE(SUM(d.downtime_minutes), 0) AS total_minutes
FROM dim_machines m
LEFT JOIN fact_downtime d ON d.machine_id = m.machine_id
GROUP BY m.machine_name
ORDER BY total_minutes;

-- name: q11_stock_risk
SELECT material_name, stock_qty, reorder_level,
       ROUND(stock_qty * 1.0 / avg_daily_consumption, 1) AS coverage_days,
       CASE WHEN stock_qty <= reorder_level THEN 'REORDER NOW'
            WHEN stock_qty <= reorder_level * 1.25 THEN 'WATCH'
            ELSE 'OK' END AS status
FROM inventory
ORDER BY coverage_days;

-- name: q12_supplier_performance
SELECT s.supplier_name,
       COUNT(*) AS deliveries,
       ROUND(100.0 * SUM(d.on_time) / COUNT(*), 2) AS on_time_pct,
       ROUND(AVG(d.delay_days), 2) AS avg_delay_days,
       ROUND(100.0 * SUM(d.qty_accepted) / SUM(d.qty_ordered), 2) AS acceptance_pct
FROM supplier_deliveries d
JOIN dim_suppliers s ON s.supplier_id = d.supplier_id
GROUP BY s.supplier_name
ORDER BY on_time_pct;
