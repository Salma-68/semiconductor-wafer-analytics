select cast(tool_key as signed) as equipment_key, trim(tool_id) as equipment, trim(tool_type) as tool_type,
       trim(process_stage) as process_stage, trim(fab_area) as fab_area
from {{ source('staging', 'stg_master_equipment') }}
