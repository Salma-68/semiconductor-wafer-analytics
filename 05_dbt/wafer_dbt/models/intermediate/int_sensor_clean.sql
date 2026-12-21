select equipment_key, reading_timestamp, temperature, pressure, vibration,
       temp_converted_from_f, is_missing_pressure, is_out_of_range
from {{ ref('int_sensor_validated') }}
where reject_rule is null
