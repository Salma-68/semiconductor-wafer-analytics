-- Grain: lot (one order per lot). Delivery against the due date and production against the target.
-- The target is pro-rated to the wafers present (target x wafers_in_lot / 25), so lots that lost a wafer in cleaning are not penalised.
-- at_risk = finished under (pro-rated) target AND on the due date itself (no schedule buffer). The data only contains completed lots.
with lots as (
    select lot_id, max(completion_timestamp) as completed_at, sum(good_units) as actual_good_units, sum(units_in) as units_in,
           count(*) as wafers_in_lot, min(equipment_key) as equipment_key, min(product_key) as product_key, avg(cycle_minutes) as avg_cycle_minutes
    from {{ ref('fact_wafer_production') }}
    group by lot_id
),
x as (
    select o.order_id, l.lot_id, o.customer, o.priority, o.priority_missing, l.product_key, l.equipment_key, o.due_date, o.target_qty,
           round(o.target_qty * l.wafers_in_lot / {{ var('wafers_per_lot') }})                                   as target_qty_prorated,
           l.actual_good_units, l.wafers_in_lot, l.completed_at, l.avg_cycle_minutes,
           l.actual_good_units - round(o.target_qty * l.wafers_in_lot / {{ var('wafers_per_lot') }})              as target_variance,
           greatest(round(o.target_qty * l.wafers_in_lot / {{ var('wafers_per_lot') }}) - l.actual_good_units, 0) as shortfall_units,
           datediff(o.due_date, date(l.completed_at))                 as slack_days,
           case when date(l.completed_at) <= o.due_date then 1 else 0 end as is_on_time,
           greatest(datediff(date(l.completed_at), o.due_date), 0)    as days_late,
           case when l.actual_good_units < round(o.target_qty * l.wafers_in_lot / {{ var('wafers_per_lot') }}) then 1 else 0 end as under_target
    from {{ ref('fact_order_target') }} o
    join lots l on l.lot_id = o.lot_id
)
select x.*,
       case when wafers_in_lot < {{ var('wafers_per_lot') }} then 1 else 0 end as is_partial_lot,
       case when slack_days = 0 then 1 else 0 end                      as zero_slack,
       case when under_target = 1 and slack_days = 0 then 1 else 0 end as at_risk
from x
