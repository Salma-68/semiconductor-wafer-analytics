select
    _stg_id, _source_file, _row_number,
    cast(substring(defect_id, 5) as signed)                       as inspection_id,
    upper(trim(wafer_no))                                         as wafer_id,
    lower(replace(trim(defect_type), '-', ' '))                   as defect_type_norm,
    nullif(trim(severity), '')                                    as severity,
    cast(substring_index(x_y, ',', 1) as decimal(7,2))            as x_mm,
    cast(substring_index(x_y, ',', -1) as decimal(7,2))           as y_mm,
    cast(`count` as signed)                                       as defect_count
from {{ source('staging', 'stg_defect_inspection') }}
