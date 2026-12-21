select row_number() over (order by equipment_key, reading_timestamp) as reading_id,
       equipment_key, reading_timestamp as `timestamp`, temperature, pressure, vibration,
       temp_converted_from_f, is_missing_pressure, is_out_of_range
from {{ ref('int_sensor_clean') }}
