-- Feeds the Data Quality Monitor page: rows read, rejected (including removed duplicates) and clean, per source.
select 'production' as source_table, cast(count(*) as signed) as staging_rows,
       cast(sum(reject_rule is not null) as signed) as rejected_rows, cast(sum(reject_rule is null) as signed) as clean_rows
from {{ ref('int_wafer_validated') }}
union all
select 'defect_inspection', cast(count(*) as signed), cast(sum(reject_rule is not null) as signed), cast(sum(reject_rule is null) as signed)
from {{ ref('int_defect_validated') }}
union all
select 'sensor_logs', cast(count(*) as signed), cast(sum(reject_rule is not null) as signed), cast(sum(reject_rule is null) as signed)
from {{ ref('int_sensor_validated') }}
union all
select 'maintenance_api', cast(count(*) as signed), cast(sum(reject_rule is not null) as signed), cast(sum(reject_rule is null) as signed)
from {{ ref('int_event_validated') }}
union all
select 'orders_targets', cast(count(*) as signed), cast(sum(reject_rule is not null) as signed), cast(sum(reject_rule is null) as signed)
from {{ ref('int_order_validated') }}
