select date_key, product_key, equipment_key from {{ ref('kpi_production_summary') }}
where final_yield_pct < 0 or final_yield_pct > 100 or first_pass_yield_pct > final_yield_pct
