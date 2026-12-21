-- Day 5: staging tables (source columns preserved as text + load metadata)
USE wafer_staging;

CREATE TABLE IF NOT EXISTS stg_production_system (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  lot_no VARCHAR(60), wafer_no VARCHAR(60), product_code VARCHAR(60), tool_id VARCHAR(60), stage VARCHAR(60),
  units_in VARCHAR(30), good_units VARCHAR(30), first_pass_good VARCHAR(30),
  start_time VARCHAR(40), end_time VARCHAR(40), planned_date VARCHAR(40),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_stg_prod_wafer (wafer_no), INDEX idx_stg_prod_lot (lot_no)
);

CREATE TABLE IF NOT EXISTS stg_defect_inspection (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  defect_id VARCHAR(40), wafer_no VARCHAR(60), defect_type VARCHAR(60), x_y VARCHAR(40), severity VARCHAR(20), `count` VARCHAR(20),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_stg_def_wafer (wafer_no)
);

CREATE TABLE IF NOT EXISTS stg_sensor_logs (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  raw_line VARCHAR(300), ts VARCHAR(40), tool VARCHAR(60),
  temp_c VARCHAR(30), temp_f VARCHAR(30), press_kpa VARCHAR(30), vib_mms VARCHAR(30),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_stg_sens_tool_ts (tool, ts)
);

CREATE TABLE IF NOT EXISTS stg_maintenance_api (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  event_id VARCHAR(40), tool VARCHAR(60), failure_type VARCHAR(40), `type` VARCHAR(40),
  start_time VARCHAR(40), end_time VARCHAR(40), action VARCHAR(120),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stg_master_equipment (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  tool_key VARCHAR(20), tool_id VARCHAR(60), tool_type VARCHAR(60), process_stage VARCHAR(60), fab_area VARCHAR(60),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stg_master_products (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_key VARCHAR(20), product_code VARCHAR(60), tech_node VARCHAR(20), package VARCHAR(40), segment VARCHAR(40),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stg_master_defects (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  defect_key VARCHAR(20), defect_type VARCHAR(60), category VARCHAR(40), severity VARCHAR(20), probable_cause VARCHAR(120),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stg_orders_targets (
  _stg_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  order_no VARCHAR(30), lot_no VARCHAR(60), customer VARCHAR(80), product_code VARCHAR(60),
  due_date VARCHAR(30), target_qty VARCHAR(20), priority VARCHAR(20),
  _source_file VARCHAR(120), _row_number INT, _ingestion_date DATE, _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
