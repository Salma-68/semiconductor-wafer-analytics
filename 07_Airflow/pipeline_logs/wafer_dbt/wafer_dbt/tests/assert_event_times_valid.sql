select event_id from {{ ref('fact_equipment_event') }}
where event_end < event_start or downtime_minutes < 0
