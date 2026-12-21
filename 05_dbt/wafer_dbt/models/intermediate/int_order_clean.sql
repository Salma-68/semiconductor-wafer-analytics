select order_id, lot_id, customer, product_key, due_date, target_qty, priority_clean as priority, priority_missing
from {{ ref('int_order_validated') }}
where reject_rule is null
