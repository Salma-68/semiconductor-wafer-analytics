CREATE DATABASE IF NOT EXISTS wafer_int;

CREATE DATABASE IF NOT EXISTS wafer_mart;

GRANT ALL PRIVILEGES ON wafer_int.*  TO 'etl_user'@'localhost';

GRANT ALL PRIVILEGES ON wafer_mart.* TO 'etl_user'@'localhost';

GRANT SELECT ON wafer_staging.* TO 'etl_user'@'localhost';

GRANT SELECT ON wafer_dw.*      TO 'etl_user'@'localhost';

GRANT SELECT ON wafer_mart.* TO 'bi_reader'@'localhost';
