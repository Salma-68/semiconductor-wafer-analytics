SELECT 'stg_production_system' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_production_system
UNION ALL
SELECT 'stg_defect_inspection' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_defect_inspection
UNION ALL
SELECT 'stg_sensor_logs' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_sensor_logs
UNION ALL
SELECT 'stg_maintenance_api' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_maintenance_api
UNION ALL
SELECT 'stg_master_equipment' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_master_equipment
UNION ALL
SELECT 'stg_master_products' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_master_products
UNION ALL
SELECT 'stg_master_defects' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_master_defects
UNION ALL
SELECT 'stg_orders_targets' AS table_name, COUNT(*) AS row_count FROM wafer_staging.stg_orders_targets
UNION ALL
SELECT 'dim_date', COUNT(*) FROM wafer_dw.dim_date
UNION ALL
SELECT 'dim_product', COUNT(*) FROM wafer_dw.dim_product
UNION ALL
SELECT 'dim_equipment', COUNT(*) FROM wafer_dw.dim_equipment
UNION ALL
SELECT 'dim_defect', COUNT(*) FROM wafer_dw.dim_defect
UNION ALL
SELECT 'fact_wafer_production', COUNT(*) FROM wafer_dw.fact_wafer_production
UNION ALL
SELECT 'fact_defect_inspection', COUNT(*) FROM wafer_dw.fact_defect_inspection
UNION ALL
SELECT 'fact_equipment_event', COUNT(*) FROM wafer_dw.fact_equipment_event
UNION ALL
SELECT 'fact_sensor_reading', COUNT(*) FROM wafer_dw.fact_sensor_reading
UNION ALL
SELECT 'fact_order_target', COUNT(*) FROM wafer_dw.fact_order_target;

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE good_units IS NULL OR TRIM(good_units) = '';

SELECT SUM(lot_no IS NULL OR TRIM(lot_no)='') AS lot_no, SUM(wafer_no IS NULL OR TRIM(wafer_no)='') AS wafer_no, SUM(product_code IS NULL OR TRIM(product_code)='') AS product_code, SUM(tool_id IS NULL OR TRIM(tool_id)='') AS tool_id, SUM(units_in IS NULL OR TRIM(units_in)='') AS units_in, SUM(start_time IS NULL OR TRIM(start_time)='') AS start_time, SUM(end_time IS NULL OR TRIM(end_time)='') AS end_time FROM wafer_staging.stg_production_system;

SELECT COUNT(*) FROM wafer_staging.stg_defect_inspection WHERE severity IS NULL OR TRIM(severity) = '';

SELECT COUNT(*) FROM wafer_staging.stg_sensor_logs WHERE press_kpa IS NULL OR press_kpa = 'NA';

SELECT COUNT(*) FROM wafer_staging.stg_maintenance_api WHERE end_time IS NULL;

SELECT `type`, COUNT(*) AS events, SUM(failure_type IS NULL) AS missing_failure_type FROM wafer_staging.stg_maintenance_api GROUP BY `type`;
SELECT COUNT(*) FROM wafer_staging.stg_orders_targets WHERE priority IS NULL OR TRIM(priority) = '';

SELECT COUNT(*) - COUNT(DISTINCT wafer_no) FROM wafer_staging.stg_production_system;

SELECT COUNT(*) - COUNT(DISTINCT defect_id) FROM wafer_staging.stg_defect_inspection;

SELECT COUNT(*) - COUNT(DISTINCT tool, ts) FROM wafer_staging.stg_sensor_logs;

SELECT COUNT(*) - COUNT(DISTINCT event_id) FROM wafer_staging.stg_maintenance_api;

SELECT COUNT(*) - COUNT(DISTINCT order_no) FROM wafer_staging.stg_orders_targets;

SELECT wafer_no, COUNT(*) AS copies FROM wafer_staging.stg_production_system GROUP BY wafer_no HAVING COUNT(*) > 1 ORDER BY copies DESC, wafer_no LIMIT 5;

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE good_units IS NOT NULL AND CAST(good_units AS SIGNED) > CAST(units_in AS SIGNED);

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE good_units IS NOT NULL AND CAST(first_pass_good AS SIGNED) > CAST(good_units AS SIGNED);

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE units_in NOT REGEXP '^[0-9]+$' OR CAST(units_in AS SIGNED) <= 0;

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE STR_TO_DATE(end_time,'%d-%m-%Y %H:%i') < STR_TO_DATE(start_time,'%d-%m-%Y %H:%i');

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE STR_TO_DATE(start_time,'%d-%m-%Y %H:%i') IS NULL OR STR_TO_DATE(end_time,'%d-%m-%Y %H:%i') IS NULL OR STR_TO_DATE(planned_date,'%d-%b-%y') IS NULL;

SELECT COUNT(*) FROM wafer_staging.stg_sensor_logs WHERE temp_c REGEXP '^-?[0-9.]+$' AND (CAST(temp_c AS DECIMAL(10,2)) < -50 OR CAST(temp_c AS DECIMAL(10,2)) > 200);

SELECT COUNT(*) FROM wafer_staging.stg_sensor_logs WHERE (press_kpa REGEXP '^-?[0-9.]+$' AND (CAST(press_kpa AS DECIMAL(10,2)) < 50 OR CAST(press_kpa AS DECIMAL(10,2)) > 150)) OR (vib_mms REGEXP '^-?[0-9.]+$' AND (CAST(vib_mms AS DECIMAL(10,3)) < 0 OR CAST(vib_mms AS DECIMAL(10,3)) > 10));

SELECT COUNT(*) FROM wafer_staging.stg_sensor_logs WHERE temp_f IS NOT NULL;

SELECT COUNT(*) FROM wafer_staging.stg_defect_inspection WHERE `count` NOT REGEXP '^[0-9]+$' OR CAST(`count` AS SIGNED) <= 0 OR x_y NOT REGEXP '^-?[0-9.]+,-?[0-9.]+$';

SELECT COUNT(*) FROM wafer_staging.stg_orders_targets WHERE target_qty NOT REGEXP '^[0-9]+$' OR CAST(target_qty AS SIGNED) <= 0;

SELECT COUNT(*) FROM wafer_staging.stg_production_system WHERE BINARY tool_id <> UPPER(TRIM(tool_id));

SELECT COUNT(*) FROM wafer_staging.stg_production_system p JOIN wafer_dw.dim_equipment e ON e.equipment = UPPER(TRIM(p.tool_id)) WHERE BINARY p.stage <> BINARY e.process_stage;

SELECT COUNT(*) FROM wafer_staging.stg_defect_inspection s LEFT JOIN wafer_dw.dim_defect d ON BINARY d.defect_type = BINARY s.defect_type WHERE d.defect_key IS NULL;

SELECT BINARY stage AS stage_value, COUNT(*) AS rows_ FROM wafer_staging.stg_production_system GROUP BY BINARY stage ORDER BY stage_value;

SELECT COUNT(*) FROM wafer_staging.stg_production_system p WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.dim_equipment e WHERE e.equipment = UPPER(TRIM(p.tool_id)));

SELECT COUNT(*) FROM wafer_staging.stg_production_system p WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.dim_product d WHERE d.product = p.product_code);

SELECT COUNT(*) FROM wafer_staging.stg_defect_inspection d WHERE NOT EXISTS (SELECT 1 FROM wafer_staging.stg_production_system p WHERE p.wafer_no = d.wafer_no);

SELECT COUNT(*) FROM wafer_staging.stg_defect_inspection s WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.dim_defect d WHERE LOWER(REPLACE(d.defect_type,'-',' ')) = LOWER(REPLACE(s.defect_type,'-',' ')));

SELECT (SELECT COUNT(*) FROM wafer_staging.stg_sensor_logs s WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.dim_equipment e WHERE e.equipment = s.tool)) + (SELECT COUNT(*) FROM wafer_staging.stg_maintenance_api m WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.dim_equipment e WHERE e.equipment = m.tool));

SELECT COUNT(*) FROM wafer_staging.stg_orders_targets o WHERE NOT EXISTS (SELECT 1 FROM wafer_staging.stg_production_system p WHERE p.lot_no = o.lot_no) OR NOT EXISTS (SELECT 1 FROM wafer_dw.dim_product d WHERE d.product = o.product_code);

SELECT 'fact_wafer_production.date_key' AS relationship, COUNT(*) AS orphans FROM wafer_dw.fact_wafer_production f LEFT JOIN wafer_dw.dim_date d ON d.date_key=f.date_key WHERE d.date_key IS NULL
UNION ALL SELECT 'fact_wafer_production.product_key', COUNT(*) FROM wafer_dw.fact_wafer_production f LEFT JOIN wafer_dw.dim_product d ON d.product_key=f.product_key WHERE d.product_key IS NULL
UNION ALL SELECT 'fact_wafer_production.equipment_key', COUNT(*) FROM wafer_dw.fact_wafer_production f LEFT JOIN wafer_dw.dim_equipment d ON d.equipment_key=f.equipment_key WHERE d.equipment_key IS NULL
UNION ALL SELECT 'fact_defect_inspection.wafer_id', COUNT(*) FROM wafer_dw.fact_defect_inspection f LEFT JOIN wafer_dw.fact_wafer_production w ON w.wafer_id=f.wafer_id WHERE w.wafer_id IS NULL
UNION ALL SELECT 'fact_defect_inspection.defect_key', COUNT(*) FROM wafer_dw.fact_defect_inspection f LEFT JOIN wafer_dw.dim_defect d ON d.defect_key=f.defect_key WHERE d.defect_key IS NULL
UNION ALL SELECT 'fact_equipment_event.equipment_key', COUNT(*) FROM wafer_dw.fact_equipment_event f LEFT JOIN wafer_dw.dim_equipment d ON d.equipment_key=f.equipment_key WHERE d.equipment_key IS NULL
UNION ALL SELECT 'fact_sensor_reading.equipment_key', COUNT(*) FROM wafer_dw.fact_sensor_reading f LEFT JOIN wafer_dw.dim_equipment d ON d.equipment_key=f.equipment_key WHERE d.equipment_key IS NULL
UNION ALL SELECT 'fact_order_target.product_key', COUNT(*) FROM wafer_dw.fact_order_target f LEFT JOIN wafer_dw.dim_product d ON d.product_key=f.product_key WHERE d.product_key IS NULL;

SELECT 'good_units > units_in' AS rule_name, COUNT(*) AS violations FROM wafer_dw.fact_wafer_production WHERE good_units > units_in
UNION ALL SELECT 'first_pass_good_units > good_units', COUNT(*) FROM wafer_dw.fact_wafer_production WHERE first_pass_good_units > good_units
UNION ALL SELECT 'completion before release', COUNT(*) FROM wafer_dw.fact_wafer_production WHERE completion_timestamp < release_timestamp
UNION ALL SELECT 'cycle_minutes differs from timestamps by more than 1 minute', COUNT(*) FROM wafer_dw.fact_wafer_production WHERE ABS(cycle_minutes - TIMESTAMPDIFF(MINUTE, release_timestamp, completion_timestamp)) > 1
UNION ALL SELECT 'event_end before event_start', COUNT(*) FROM wafer_dw.fact_equipment_event WHERE event_end < event_start
UNION ALL SELECT 'downtime_minutes differs from event duration', COUNT(*) FROM wafer_dw.fact_equipment_event WHERE downtime_minutes <> TIMESTAMPDIFF(MINUTE, event_start, event_end)
UNION ALL SELECT 'target_qty <= 0', COUNT(*) FROM wafer_dw.fact_order_target WHERE target_qty <= 0
UNION ALL SELECT 'order lot has no production wafers', COUNT(*) FROM wafer_dw.fact_order_target o WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.fact_wafer_production w WHERE w.lot_id = o.lot_id)
UNION ALL SELECT 'production lot has no order', COUNT(DISTINCT w.lot_id) FROM wafer_dw.fact_wafer_production w WHERE NOT EXISTS (SELECT 1 FROM wafer_dw.fact_order_target o WHERE o.lot_id = w.lot_id);

SELECT MAX(STR_TO_DATE(end_time,'%d-%m-%Y %H:%i')) AS latest_completion, MAX(_loaded_at) AS loaded_at, MAX(_ingestion_date) AS ingestion_date FROM wafer_staging.stg_production_system;

SELECT tool, COUNT(DISTINCT ts) AS readings FROM wafer_staging.stg_sensor_logs GROUP BY tool HAVING COUNT(DISTINCT ts) < 84;

SELECT 'production wafers' AS measure, (SELECT COUNT(DISTINCT wafer_no) FROM wafer_staging.stg_production_system) AS staging, (SELECT COUNT(*) FROM wafer_dw.fact_wafer_production WHERE completion_timestamp >= '2026-01-01' AND completion_timestamp < '2026-01-08') AS mart
UNION ALL SELECT 'production units_in', (SELECT SUM(u) FROM (SELECT MAX(CAST(units_in AS SIGNED)) AS u FROM wafer_staging.stg_production_system GROUP BY wafer_no) x), (SELECT SUM(units_in) FROM wafer_dw.fact_wafer_production WHERE completion_timestamp >= '2026-01-01' AND completion_timestamp < '2026-01-08')
UNION ALL SELECT 'defect rows (valid wafers, distinct ids)', (SELECT COUNT(DISTINCT d.defect_id) FROM wafer_staging.stg_defect_inspection d WHERE EXISTS (SELECT 1 FROM wafer_staging.stg_production_system p WHERE p.wafer_no = d.wafer_no)), (SELECT COUNT(*) FROM wafer_dw.fact_defect_inspection i JOIN wafer_dw.fact_wafer_production w ON w.wafer_id = i.wafer_id WHERE w.completion_timestamp >= '2026-01-01' AND completion_timestamp < '2026-01-08')
UNION ALL SELECT 'sensor readings (distinct tool + time)', (SELECT COUNT(*) FROM (SELECT DISTINCT tool, ts FROM wafer_staging.stg_sensor_logs) x), (SELECT COUNT(*) FROM wafer_dw.fact_sensor_reading WHERE `timestamp` >= '2026-01-01' AND `timestamp` < '2026-01-08')
UNION ALL SELECT 'maintenance events', (SELECT COUNT(*) FROM wafer_staging.stg_maintenance_api), (SELECT COUNT(*) FROM wafer_dw.fact_equipment_event WHERE event_start >= '2026-01-01' AND event_start < '2026-01-08')
UNION ALL SELECT 'orders', (SELECT COUNT(*) FROM wafer_staging.stg_orders_targets), (SELECT COUNT(*) FROM wafer_dw.fact_order_target WHERE lot_id IN (SELECT DISTINCT lot_id FROM wafer_dw.fact_wafer_production WHERE completion_timestamp >= '2026-01-01' AND completion_timestamp < '2026-01-08'));

