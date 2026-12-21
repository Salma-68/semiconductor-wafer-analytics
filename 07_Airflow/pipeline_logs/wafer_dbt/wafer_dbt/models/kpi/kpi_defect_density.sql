-- Grain: date_key x equipment_key. Defect density = defects / (wafers inspected x wafer area).
with w as (select wafer_id, date_key, equipment_key from {{ ref('fact_wafer_production') }}),
d as (select wafer_id, sum(defect_count) as defects from {{ ref('fact_defect_inspection') }} group by wafer_id)
select
    w.date_key, w.equipment_key,
    count(*)                                                                         as wafers_inspected,
    coalesce(sum(d.defects), 0)                                                      as total_defects,
    round(coalesce(sum(d.defects), 0) / (count(*) * {{ var('wafer_area_cm2') }}), 5) as defects_per_cm2
from w left join d on d.wafer_id = w.wafer_id
group by w.date_key, w.equipment_key
