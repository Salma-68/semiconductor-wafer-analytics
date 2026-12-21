select event_id, equipment_key, event_type, event_start, event_end, downtime_minutes, failure_code, action
from {{ ref('int_event_validated') }}
where reject_rule is null
