-- Grain: calendar date x tool. Availability, performance, quality and OEE.
-- Assumptions (no schedule or idle-time data exists): available time = 1,440 min per day; run time = available - downtime;
-- an event counts on the day it starts; performance = benchmark cycle (product average) / actual cycle, capped at 1.
with grid as (
    select dt.`date`, e.equipment_key
    from (select distinct `date` from {{ ref('dim_date') }}) dt
    cross join {{ ref('dim_equipment') }} e
),
bench as (select product_key, avg(cycle_minutes) as bench_cycle from {{ ref('fact_wafer_production') }} group by product_key),
prod as (
    select d.`date`, f.equipment_key,
           count(*) as wafers, sum(f.units_in) as units_in, sum(f.good_units) as good_units,
           sum(f.cycle_minutes) as cycle_minutes_total, sum(b.bench_cycle) as benchmark_cycle_total
    from {{ ref('fact_wafer_production') }} f
    join (select distinct date_key, `date` from {{ ref('dim_date') }}) d on d.date_key = f.date_key
    join bench b on b.product_key = f.product_key
    group by d.`date`, f.equipment_key
),
ev as (
    select date(event_start) as `date`, equipment_key,
           sum(case when event_type = 'Unplanned Failure' then downtime_minutes else 0 end)   as unplanned_downtime_minutes,
           sum(case when event_type = 'Planned Maintenance' then downtime_minutes else 0 end) as planned_downtime_minutes,
           sum(case when event_type = 'Unplanned Failure' then 1 else 0 end)                  as failures
    from {{ ref('fact_equipment_event') }}
    group by date(event_start), equipment_key
)
select
    g.`date`, g.equipment_key,
    1440                                                                                         as available_minutes,
    coalesce(ev.planned_downtime_minutes, 0)                                                     as planned_downtime_minutes,
    coalesce(ev.unplanned_downtime_minutes, 0)                                                   as unplanned_downtime_minutes,
    coalesce(ev.failures, 0)                                                                     as failures,
    greatest(1440 - coalesce(ev.planned_downtime_minutes, 0) - coalesce(ev.unplanned_downtime_minutes, 0), 0) as run_minutes,
    coalesce(p.wafers, 0) as wafers, coalesce(p.units_in, 0) as units_in, coalesce(p.good_units, 0) as good_units,
    p.cycle_minutes_total, p.benchmark_cycle_total,
    round(greatest(1440 - coalesce(ev.planned_downtime_minutes, 0) - coalesce(ev.unplanned_downtime_minutes, 0), 0) / 1440 * 100, 2) as availability_pct,
    round(least(1, p.benchmark_cycle_total / p.cycle_minutes_total) * 100, 2)                    as performance_pct,
    round(p.good_units / p.units_in * 100, 2)                                                    as quality_pct,
    round(greatest(1440 - coalesce(ev.planned_downtime_minutes, 0) - coalesce(ev.unplanned_downtime_minutes, 0), 0) / 1440
          * least(1, p.benchmark_cycle_total / p.cycle_minutes_total) * (p.good_units / p.units_in) * 100, 2) as oee_pct
from grid g
left join prod p on p.`date` = g.`date` and p.equipment_key = g.equipment_key
left join ev on ev.`date` = g.`date` and ev.equipment_key = g.equipment_key
