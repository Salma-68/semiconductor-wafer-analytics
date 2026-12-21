select product_key, product, technology_node, package, customer_segment from {{ ref('stg_products') }}
