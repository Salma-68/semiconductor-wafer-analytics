{{ config(materialized='table') }}
-- Rule order: wafer not in production, parent wafer rejected, duplicate id, unknown defect type.
with d as (
    select d.*, t.defect_key, t.severity as default_severity
    from {{ ref('stg_defects') }} d
    left join {{ ref('stg_defect_types') }} t on t.defect_type_norm = d.defect_type_norm
),
all_wafers as (select distinct wafer_id from {{ ref('int_wafer_validated') }}),
flagged as (
    select d.*,
           case when aw.wafer_id is null then 'wafer_not_in_production'
                when wc.wafer_id is null then 'parent_wafer_rejected' end as rule_1
    from d
    left join all_wafers aw on aw.wafer_id = d.wafer_id
    left join {{ ref('int_wafer_clean') }} wc on wc.wafer_id = d.wafer_id
),
ranked as (
    select flagged.*,
           case when rule_1 is null then row_number() over (partition by inspection_id order by _stg_id) end as rn
    from flagged
)
select ranked.*,
    case when rule_1 is not null   then rule_1
         when rn > 1               then 'duplicate_defect_id'
         when defect_key is null   then 'unknown_defect_type'
    end as reject_rule
from ranked
