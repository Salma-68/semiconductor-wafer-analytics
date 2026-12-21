-- Wafer manufacturing star schema (MySQL 8+)
-- WARNING: drops and recreates wafer_dw (v2 adds first_pass_good_units, action, fact_order_target)
DROP DATABASE IF EXISTS wafer_dw;
CREATE DATABASE wafer_dw;
USE wafer_dw;

-- ---------- Dimensions ----------
CREATE TABLE dim_date (
  date_key  INT PRIMARY KEY,
  date      DATE NOT NULL,
  week      TINYINT NOT NULL,
  month     CHAR(7) NOT NULL,
  quarter   CHAR(7) NOT NULL,
  shift     CHAR(1) NOT NULL,
  UNIQUE KEY uq_date_shift (date, shift)
);

CREATE TABLE dim_product (
  product_key      INT PRIMARY KEY,
  product          VARCHAR(40) NOT NULL,
  technology_node  VARCHAR(10) NOT NULL,
  package          VARCHAR(20) NOT NULL,
  customer_segment VARCHAR(20) NOT NULL
);

CREATE TABLE dim_equipment (
  equipment_key INT PRIMARY KEY,
  equipment     VARCHAR(20) NOT NULL,
  tool_type     VARCHAR(40) NOT NULL,
  process_stage VARCHAR(30) NOT NULL,
  fab_area      VARCHAR(30) NOT NULL
);

CREATE TABLE dim_defect (
  defect_key     INT PRIMARY KEY,
  defect_type    VARCHAR(40) NOT NULL,
  category       VARCHAR(30) NOT NULL,
  severity       VARCHAR(10) NOT NULL,
  probable_cause VARCHAR(80) NOT NULL
);

-- ---------- Facts ----------
CREATE TABLE fact_wafer_production (
  wafer_id                VARCHAR(30) PRIMARY KEY,
  lot_id                  VARCHAR(20) NOT NULL,
  date_key                INT NOT NULL,
  product_key             INT NOT NULL,
  equipment_key           INT NOT NULL,
  units_in                INT NOT NULL,
  good_units              INT NOT NULL,
  first_pass_good_units   INT NOT NULL,
  cycle_minutes           DECIMAL(8,1) NOT NULL,
  release_timestamp       DATETIME NOT NULL,
  completion_timestamp    DATETIME NOT NULL,
  planned_completion_date DATE NOT NULL,
  CONSTRAINT chk_units CHECK (good_units >= 0 AND good_units <= units_in),
  CONSTRAINT chk_first_pass CHECK (first_pass_good_units >= 0 AND first_pass_good_units <= good_units),
  CONSTRAINT chk_times CHECK (completion_timestamp >= release_timestamp),
  FOREIGN KEY (date_key)      REFERENCES dim_date(date_key),
  FOREIGN KEY (product_key)   REFERENCES dim_product(product_key),
  FOREIGN KEY (equipment_key) REFERENCES dim_equipment(equipment_key),
  INDEX idx_lot (lot_id)
);

CREATE TABLE fact_defect_inspection (
  inspection_id INT PRIMARY KEY,
  wafer_id      VARCHAR(30) NOT NULL,
  defect_key    INT NOT NULL,
  defect_count  INT NOT NULL,
  severity      VARCHAR(10) NOT NULL,
  x_mm          DECIMAL(7,2) NOT NULL,
  y_mm          DECIMAL(7,2) NOT NULL,
  FOREIGN KEY (wafer_id)   REFERENCES fact_wafer_production(wafer_id),
  FOREIGN KEY (defect_key) REFERENCES dim_defect(defect_key)
);

CREATE TABLE fact_equipment_event (
  event_id         INT PRIMARY KEY,
  equipment_key    INT NOT NULL,
  event_type       VARCHAR(25) NOT NULL,
  event_start      DATETIME NOT NULL,
  event_end        DATETIME NOT NULL,
  downtime_minutes INT NOT NULL,
  failure_code     VARCHAR(20) NOT NULL,
  action           VARCHAR(80) NOT NULL,
  CONSTRAINT chk_event_time CHECK (event_end >= event_start AND downtime_minutes >= 0),
  FOREIGN KEY (equipment_key) REFERENCES dim_equipment(equipment_key),
  INDEX idx_eq_start (equipment_key, event_start)
);

CREATE TABLE fact_sensor_reading (
  reading_id    INT PRIMARY KEY,
  equipment_key INT NOT NULL,
  timestamp     DATETIME NOT NULL,
  temperature   DECIMAL(7,2) NOT NULL,
  pressure      DECIMAL(7,2) NOT NULL,
  vibration     DECIMAL(6,3) NOT NULL,
  FOREIGN KEY (equipment_key) REFERENCES dim_equipment(equipment_key),
  INDEX idx_eq_ts (equipment_key, timestamp)
);

CREATE TABLE fact_order_target (
  order_id     VARCHAR(12) PRIMARY KEY,
  lot_id       VARCHAR(20) NOT NULL,
  customer     VARCHAR(40) NOT NULL,
  product_key  INT NOT NULL,
  due_date     DATE NOT NULL,
  target_qty   INT NOT NULL,
  priority     VARCHAR(10) NOT NULL,
  CONSTRAINT chk_target CHECK (target_qty > 0),
  FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
  INDEX idx_order_lot (lot_id)
);
