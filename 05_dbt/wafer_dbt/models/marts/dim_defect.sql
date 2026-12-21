select defect_key, defect_type, category, severity, probable_cause from {{ ref('stg_defect_types') }}
