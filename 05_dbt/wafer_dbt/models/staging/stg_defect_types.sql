select cast(defect_key as signed) as defect_key, trim(defect_type) as defect_type,
       lower(replace(trim(defect_type), '-', ' ')) as defect_type_norm,
       trim(category) as category, trim(severity) as severity, trim(probable_cause) as probable_cause
from {{ source('staging', 'stg_master_defects') }}
