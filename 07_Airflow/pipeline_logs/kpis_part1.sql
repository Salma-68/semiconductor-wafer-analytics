USE wafer_dw;

-- 1) Yield, scrap rate and cycle time by product
CREATE OR REPLACE VIEW vw_kpi_by_product AS
SELECT p.product, p.technology_node,
       COUNT(*)                                             AS wafers,
       SUM(f.units_in)                                      AS units_in,
       SUM(f.good_units)                                    AS good_units,
       ROUND(SUM(f.good_units) / SUM(f.units_in) * 100, 2)  AS final_yield_pct,
       ROUND(SUM(f.units_in - f.good_units) / SUM(f.units_in) * 100, 2) AS scrap_rate_pct,
       ROUND(AVG(f.cycle_minutes), 1)                       AS avg_cycle_minutes
FROM fact_wafer_production f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product, p.technology_node;

-- 2) Same KPIs by equipment (shows the bad-actor tools)
CREATE OR REPLACE VIEW vw_kpi_by_equipment AS
SELECT e.equipment, e.tool_type, e.process_stage, e.fab_area,
       COUNT(*)                                             AS wafers,
       ROUND(SUM(f.good_units) / SUM(f.units_in) * 100, 2)  AS final_yield_pct,
       ROUND(SUM(f.units_in - f.good_units) / SUM(f.units_in) * 100, 2) AS scrap_rate_pct,
       ROUND(AVG(f.cycle_minutes), 1)                       AS avg_cycle_minutes
FROM fact_wafer_production f
JOIN dim_equipment e ON e.equipment_key = f.equipment_key
GROUP BY e.equipment, e.tool_type, e.process_stage, e.fab_area;

-- 3) Yield, throughput and cycle time by shift
CREATE OR REPLACE VIEW vw_kpi_by_shift AS
SELECT d.shift,
       COUNT(*)                                             AS wafers,
       ROUND(SUM(f.good_units) / SUM(f.units_in) * 100, 2)  AS final_yield_pct,
       ROUND(AVG(f.cycle_minutes), 1)                       AS avg_cycle_minutes
FROM fact_wafer_production f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.shift;

-- 4) Daily throughput (wafers completed per day)
CREATE OR REPLACE VIEW vw_kpi_daily_throughput AS
SELECT d.date,
       COUNT(*)                                             AS wafers_completed,
       SUM(f.good_units)                                    AS good_units,
       ROUND(SUM(f.good_units) / SUM(f.units_in) * 100, 2)  AS final_yield_pct
FROM fact_wafer_production f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.date;

-- 5) Defect density per equipment (300 mm wafer area = 706.86 cm2)
CREATE OR REPLACE VIEW vw_kpi_defect_density AS
SELECT e.equipment, e.process_stage,
       COUNT(*)                                             AS wafers_inspected,
       SUM(IFNULL(x.defects, 0))                            AS total_defects,
       ROUND(SUM(IFNULL(x.defects, 0)) / (COUNT(*) * 706.86), 5) AS defects_per_cm2
FROM fact_wafer_production f
JOIN dim_equipment e ON e.equipment_key = f.equipment_key
LEFT JOIN (SELECT wafer_id, SUM(defect_count) AS defects
           FROM fact_defect_inspection GROUP BY wafer_id) x
       ON x.wafer_id = f.wafer_id
GROUP BY e.equipment, e.process_stage;

-- 6) Lot-level on-time completion
CREATE OR REPLACE VIEW vw_lot_on_time AS
SELECT lot_id,
       MAX(completion_timestamp)       AS completed_at,
       MIN(planned_completion_date)    AS planned_date,
       CASE WHEN DATE(MAX(completion_timestamp)) <= MIN(planned_completion_date)
            THEN 1 ELSE 0 END          AS on_time
FROM fact_wafer_production
GROUP BY lot_id;

-- ---------- Checks: run these after creating the views ----------
-- Overall final yield (expect about 90.44)
SELECT ROUND(SUM(good_units) / SUM(units_in) * 100, 2) AS overall_final_yield_pct
FROM fact_wafer_production;

-- Overall on-time completion %
SELECT ROUND(AVG(on_time) * 100, 1) AS on_time_completion_pct FROM vw_lot_on_time;

-- Lowest-yield tools first
SELECT * FROM vw_kpi_by_equipment ORDER BY final_yield_pct ASC LIMIT 8;
