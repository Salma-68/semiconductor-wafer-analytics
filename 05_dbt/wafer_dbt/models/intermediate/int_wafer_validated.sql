{{ config(materialized='table', post_hook=["{{ create_index(this, 'wafer_id') }}"]) }}
-- Every production row with the first rule it breaks (reject_rule is NULL for clean rows).
-- Rule order: duplicate, missing good units, good > in, completion before release, unknown tool, unknown product.
with base as (
    select p.*, e.equipment_key, pr.product_key,
           row_number() over (partition by p.wafer_id order by p._stg_id) as rn
    from {{ ref('stg_production') }} p
    left join {{ ref('stg_equipment') }} e  on e.equipment = p.tool
    left join {{ ref('stg_products') }}  pr on pr.product = p.product_code
)
select base.*,
    case when rn > 1                                          then 'duplicate_wafer_no'
         when good_units is null                              then 'good_units_not_null'
         when good_units > units_in                           then 'good_units_le_units_in'
         when completion_timestamp < release_timestamp        then 'completion_ge_release'
         when equipment_key is null                           then 'unknown_tool'
         when product_key is null                             then 'unknown_product'
    end as reject_rule
from base
