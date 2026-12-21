-- Control totals: rows in wafer_dw (loaded directly from the CSVs) must equal pipeline rows plus the rows the pipeline legitimately rejected.
-- Duplicates and rows for non-existent wafers are extra copies, so they are not part of the control count.
-- The test returns the tables that do not reconcile; it passes when none are returned.
select * from (
    select 'fact_wafer_production' as table_name,
           (select count(*) from {{ source('control', 'fact_wafer_production') }}) as control_rows,
           (select count(*) from {{ ref('fact_wafer_production') }})
             + (select count(*) from {{ ref('int_wafer_validated') }} where reject_rule not in ('duplicate_wafer_no')) as pipeline_rows
    union all
    select 'fact_defect_inspection',
           (select count(*) from {{ source('control', 'fact_defect_inspection') }}),
           (select count(*) from {{ ref('fact_defect_inspection') }})
             + (select count(*) from {{ ref('int_defect_validated') }} where reject_rule = 'parent_wafer_rejected')
    union all
    select 'fact_sensor_reading',
           (select count(*) from {{ source('control', 'fact_sensor_reading') }}),
           (select count(*) from {{ ref('fact_sensor_reading') }})
    union all
    select 'fact_equipment_event',
           (select count(*) from {{ source('control', 'fact_equipment_event') }}),
           (select count(*) from {{ ref('fact_equipment_event') }})
             + (select count(*) from {{ ref('int_event_validated') }} where reject_rule = 'open_event_held')
    union all
    select 'fact_order_target',
           (select count(*) from {{ source('control', 'fact_order_target') }}),
           (select count(*) from {{ ref('fact_order_target') }})
) r
where control_rows <> pipeline_rows
