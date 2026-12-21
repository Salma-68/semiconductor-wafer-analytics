select equipment_key, equipment, tool_type, process_stage, fab_area from {{ ref('stg_equipment') }}
