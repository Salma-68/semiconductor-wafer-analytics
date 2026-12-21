select
    _stg_id, _source_file, _row_number,
    str_to_date(replace(ts, 'Z', ''), '%Y-%m-%dT%H:%i:%s')        as reading_timestamp,
    upper(trim(tool))                                             as tool,
    cast(nullif(trim(temp_c), '') as decimal(10,2))               as temp_c,
    cast(nullif(trim(temp_f), '') as decimal(10,2))               as temp_f,
    case when press_kpa is null or trim(press_kpa) in ('', 'NA') then null
         else cast(press_kpa as decimal(10,2)) end                as pressure,
    cast(nullif(trim(vib_mms), '') as decimal(10,3))              as vibration
from {{ source('staging', 'stg_sensor_logs') }}
