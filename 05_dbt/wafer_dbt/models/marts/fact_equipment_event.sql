select event_id, equipment_key, event_type, event_start, event_end, downtime_minutes, failure_code, action,
       round(downtime_minutes / 60, 2) as repair_hours
from {{ ref('int_event_clean') }}
