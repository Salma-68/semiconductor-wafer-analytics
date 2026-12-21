select cast(product_key as signed) as product_key, trim(product_code) as product, trim(tech_node) as technology_node,
       trim(package) as package, trim(segment) as customer_segment
from {{ source('staging', 'stg_master_products') }}
