{{ config(materialized='table') }}
with o as (
    select o.*, pr.product_key,
           row_number() over (partition by o.order_id order by o._stg_id) as rn
    from {{ ref('stg_orders') }} o
    left join {{ ref('stg_products') }} pr on pr.product = o.product_code
),
lots as (select lot_id from {{ ref('int_wafer_clean') }} group by lot_id)
select o.*,
    case when o.priority is null then 1 else 0 end   as priority_missing,
    coalesce(o.priority, 'Unassigned')               as priority_clean,
    case when o.rn > 1                then 'duplicate_order_no'
         when o.product_key is null   then 'unknown_product'
         when l.lot_id is null        then 'lot_not_in_production' end as reject_rule
from o
left join lots l on l.lot_id = o.lot_id
