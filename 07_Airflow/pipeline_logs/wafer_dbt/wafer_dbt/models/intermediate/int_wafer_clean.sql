-- Clean wafers plus engineered fields: cycle minutes, shift and date_key.
select
    wafer_id, lot_id, product_key, equipment_key, units_in, good_units, first_pass_good_units,
    release_timestamp, completion_timestamp, planned_completion_date,
    round(timestampdiff(second, release_timestamp, completion_timestamp) / 60, 1) as cycle_minutes,
    case when hour(completion_timestamp) between 6 and 13 then 'A'
         when hour(completion_timestamp) between 14 and 21 then 'B' else 'C' end  as completion_shift,
    datediff(date(completion_timestamp), '{{ var("start_date") }}') * 3
      + case when hour(completion_timestamp) between 6 and 13 then 1
             when hour(completion_timestamp) between 14 and 21 then 2 else 3 end  as date_key
from {{ ref('int_wafer_validated') }}
where reject_rule is null
