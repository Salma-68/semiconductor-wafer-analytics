select
    _stg_id, _source_file, _row_number,
    trim(order_no)                                                as order_id,
    upper(trim(lot_no))                                           as lot_id,
    trim(customer)                                                as customer,
    trim(product_code)                                            as product_code,
    str_to_date(due_date, '%d/%m/%Y')                             as due_date,
    cast(target_qty as signed)                                    as target_qty,
    nullif(trim(priority), '')                                    as priority
from {{ source('staging', 'stg_orders_targets') }}
