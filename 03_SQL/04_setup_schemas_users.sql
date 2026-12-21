CREATE DATABASE IF NOT EXISTS wafer_staging;
CREATE DATABASE IF NOT EXISTS wafer_audit;
USE wafer_audit;

CREATE TABLE IF NOT EXISTS audit_pipeline_run (
  run_id         BIGINT AUTO_INCREMENT PRIMARY KEY,
  dag_id         VARCHAR(60) NOT NULL,
  task_id        VARCHAR(60) NOT NULL,
  source_name    VARCHAR(40) NOT NULL DEFAULT 'ALL',
  started_at     DATETIME NOT NULL,
  finished_at    DATETIME NULL,
  status         VARCHAR(12) NOT NULL,
  rows_read      INT NULL,
  rows_loaded    INT NULL,
  rows_rejected  INT NULL,
  error_message  TEXT NULL,
  INDEX idx_run_started (started_at)
);

CREATE TABLE IF NOT EXISTS audit_rejected_rows (
  reject_id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  run_id             BIGINT NOT NULL,
  source_file        VARCHAR(120) NOT NULL,
  source_row_number  INT NULL,
  rule_name          VARCHAR(60) NOT NULL,
  raw_record         JSON NULL,
  rejected_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (run_id) REFERENCES audit_pipeline_run(run_id),
  INDEX idx_reject_rule (rule_name)
);

CREATE TABLE IF NOT EXISTS audit_dq_result (
  result_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
  run_id       BIGINT NOT NULL,
  test_name    VARCHAR(80) NOT NULL,
  table_name   VARCHAR(80) NOT NULL,
  status       VARCHAR(8) NOT NULL,
  failed_rows  INT NOT NULL DEFAULT 0,
  tested_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (run_id) REFERENCES audit_pipeline_run(run_id)
);

-- ---------- Users (CHANGE THE PASSWORDS before using) ----------
-- etl_user: used by Python loaders, dbt and Airflow
CREATE USER IF NOT EXISTS 'etl_user'@'localhost' IDENTIFIED BY 'Chg_Me_Etl#2026x';
GRANT ALL PRIVILEGES ON wafer_staging.* TO 'etl_user'@'localhost';
GRANT ALL PRIVILEGES ON wafer_audit.*   TO 'etl_user'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, CREATE VIEW
      ON wafer_dw.* TO 'etl_user'@'localhost';

-- bi_reader: used by Power BI (read only)
CREATE USER IF NOT EXISTS 'bi_reader'@'localhost' IDENTIFIED BY 'Chg_Me_Bi#2026x';
GRANT SELECT ON wafer_dw.* TO 'bi_reader'@'localhost';

FLUSH PRIVILEGES;
