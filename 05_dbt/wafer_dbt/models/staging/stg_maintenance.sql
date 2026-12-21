select
    _stg_id, _source_file, _row_number,
    cast(substring(event_id, 5) as signed)                        as event_id,
    upper(trim(tool))                                             as tool,
    trim(`type`)                                                  as event_type,
    coalesce(nullif(trim(failure_type), ''), 'NONE')              as failure_code,
    str_to_date(replace(start_time, 'Z', ''), '%Y-%m-%dT%H:%i:%s') as event_start,
    str_to_date(replace(end_time, 'Z', ''), '%Y-%m-%dT%H:%i:%s')   as event_end,
    action
from {{ source('staging', 'stg_maintenance_api') }}
