select order_id from {{ ref('fact_order_target') }} where target_qty <= 0
