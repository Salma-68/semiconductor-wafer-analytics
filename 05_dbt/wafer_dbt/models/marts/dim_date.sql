-- One row per calendar date and shift (A, B, C). date_key = days since start_date x 3 + shift number.
with recursive days as (
    select cast('{{ var("start_date") }}' as date) as d
    union all
    select d + interval 1 day from days where d < cast('{{ var("end_date") }}' as date)
),
shifts as (
    select 'A' as shift_code, 1 as n union all select 'B', 2 union all select 'C', 3
)
select
    datediff(d, '{{ var("start_date") }}') * 3 + n   as date_key,
    d                                                as `date`,
    week(d, 3)                                       as week,
    date_format(d, '%Y-%m')                          as month,
    concat(year(d), '-Q', quarter(d))                as quarter,
    shift_code                                       as `shift`
from days cross join shifts
