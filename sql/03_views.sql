-- Reusable report views (MySQL 8 / SQLite compatible)

DROP VIEW IF EXISTS vw_production_enriched;
CREATE VIEW vw_production_enriched AS
SELECT p.production_id, p.date, p.month, p.week, p.shift,
       m.machine_id, m.machine_name, pr.product_id, pr.product_name,
       p.planned_minutes, p.downtime_minutes, p.run_minutes,
       p.ideal_cycle_sec, p.target_qty, p.actual_qty
FROM fact_production p
JOIN dim_machines m  ON m.machine_id = p.machine_id
JOIN dim_products pr ON pr.product_id = p.product_id;

DROP VIEW IF EXISTS vw_machine_oee;
CREATE VIEW vw_machine_oee AS
WITH prod AS (
    SELECT machine_id,
           SUM(planned_minutes)                         AS planned_min,
           SUM(run_minutes)                             AS run_min,
           SUM(actual_qty)                              AS actual_qty,
           SUM(actual_qty * ideal_cycle_sec / 60.0)     AS ideal_min
    FROM fact_production GROUP BY machine_id
), qual AS (
    SELECT machine_id, SUM(good_qty) AS good_qty, SUM(inspected_qty) AS inspected_qty
    FROM fact_quality GROUP BY machine_id
)
SELECT m.machine_id, m.machine_name,
       ROUND(100.0 * prod.run_min / prod.planned_min, 2)                             AS availability_pct,
       ROUND(100.0 * prod.ideal_min / prod.run_min, 2)                               AS performance_pct,
       ROUND(100.0 * qual.good_qty / qual.inspected_qty, 2)                          AS quality_pct,
       ROUND((prod.run_min * 1.0 / prod.planned_min) * (prod.ideal_min / prod.run_min)
             * (qual.good_qty * 1.0 / qual.inspected_qty) * 100, 2)                  AS oee_pct
FROM dim_machines m
JOIN prod ON prod.machine_id = m.machine_id
JOIN qual ON qual.machine_id = m.machine_id;
