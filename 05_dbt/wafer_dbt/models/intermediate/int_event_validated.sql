{{ config(materialized='table') }}
select e.*, q.equipment_key,
       timestampdiff(minute, e.event_start, e.event_end) as downtime_minutes,
       case when q.equipment_key is null          then 'unknown_tool'
            when e.event_end is null              then 'open_event_held'
            when e.event_end < e.event_start      then 'event_end_ge_start' end as reject_rule
from {{ ref('stg_maintenance') }} e
left join {{ ref('stg_equipment') }} q on q.equipment = e.tool
