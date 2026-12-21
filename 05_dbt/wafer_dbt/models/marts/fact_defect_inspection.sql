{{ config(post_hook=["{{ create_index(this, 'wafer_id') }}"]) }}
select inspection_id, wafer_id, defect_key, defect_count,
       coalesce(severity, default_severity)           as severity,
       x_mm, y_mm,
       case when severity is null then 1 else 0 end   as severity_imputed
from {{ ref('int_defect_clean') }}
