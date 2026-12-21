-- Feeds the Data Quality Monitor page: rejected, removed or held-back rows by source and rule.
select 'production' as source_table, reject_rule as rule_name, count(*) as `rows` from {{ ref('int_wafer_validated') }} where reject_rule is not null group by reject_rule
union all
select 'defect_inspection', reject_rule, count(*) from {{ ref('int_defect_validated') }} where reject_rule is not null group by reject_rule
union all
select 'sensor_logs', reject_rule, count(*) from {{ ref('int_sensor_validated') }} where reject_rule is not null group by reject_rule
union all
select 'maintenance_api', reject_rule, count(*) from {{ ref('int_event_validated') }} where reject_rule is not null group by reject_rule
union all
select 'orders_targets', reject_rule, count(*) from {{ ref('int_order_validated') }} where reject_rule is not null group by reject_rule
