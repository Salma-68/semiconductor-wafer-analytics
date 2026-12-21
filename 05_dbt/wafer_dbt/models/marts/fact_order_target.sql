{{ config(post_hook=["{{ create_index(this, 'lot_id') }}"]) }}
select order_id, lot_id, customer, product_key, due_date, target_qty, priority, priority_missing
from {{ ref('int_order_clean') }}
