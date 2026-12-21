select inspection_id, wafer_id, defect_key, defect_count, x_mm, y_mm, severity, default_severity
from {{ ref('int_defect_validated') }}
where reject_rule is null
