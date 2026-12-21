{{ config(materialized='table') }}
-- Readings are never dropped for being implausible: they are flagged. Only duplicates and unknown tools are removed.
with s as (
    select s.*, e.equipment_key,
           coalesce(s.temp_c, round((s.temp_f - 32) * 5 / 9, 2)) as temperature,
           row_number() over (partition by e.equipment_key, s.reading_timestamp order by s._stg_id) as rn
    from {{ ref('stg_sensor') }} s
    left join {{ ref('stg_equipment') }} e on e.equipment = s.tool
)
select s.*,
    case when temp_c is null and temp_f is not null then 1 else 0 end as temp_converted_from_f,
    case when pressure is null then 1 else 0 end                      as is_missing_pressure,
    case when temperature < {{ var('temp_min_c') }} or temperature > {{ var('temp_max_c') }}
           or pressure < {{ var('pressure_min_kpa') }} or pressure > {{ var('pressure_max_kpa') }}
           or vibration < 0 or vibration > {{ var('vibration_max_mms') }} then 1 else 0 end as is_out_of_range,
    case when equipment_key is null then 'unknown_tool'
         when rn > 1 then 'duplicate_reading' end                      as reject_rule
from s
