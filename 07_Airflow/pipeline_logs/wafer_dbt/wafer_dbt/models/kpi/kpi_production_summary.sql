-- Grain: date_key x product_key x equipment_key. Additive columns plus ready-made ratios.
-- Power BI should sum the additive columns and compute ratios in DAX so any slice is correct.
select
    date_key, product_key, equipment_key,
    count(*)                                                             as wafers,
    sum(units_in)                                                        as units_in,
    sum(good_units)                                                      as good_units,
    sum(first_pass_good_units)                                           as first_pass_good_units,
    sum(units_in - good_units)                                           as scrap_units,
    sum(cycle_minutes)                                                   as cycle_minutes_total,
    round(sum(good_units) / sum(units_in) * 100, 2)                      as final_yield_pct,
    round(sum(first_pass_good_units) / sum(units_in) * 100, 2)           as first_pass_yield_pct,
    round(sum(units_in - good_units) / sum(units_in) * 100, 2)           as scrap_rate_pct,
    round(avg(cycle_minutes), 1)                                         as avg_cycle_minutes
from {{ ref('fact_wafer_production') }}
group by date_key, product_key, equipment_key
