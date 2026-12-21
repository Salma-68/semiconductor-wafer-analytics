-- Light clean-up of the production export: trim, upper-case, cast, parse dates. No rows are removed here.
select
    _stg_id, _source_file, _row_number,
    upper(trim(lot_no))                                                   as lot_id,
    upper(trim(wafer_no))                                                 as wafer_id,
    trim(product_code)                                                    as product_code,
    upper(trim(tool_id))                                                  as tool,
    concat(upper(left(trim(stage), 1)), lower(substring(trim(stage), 2))) as stage,
    cast(nullif(trim(units_in), '') as signed)                            as units_in,
    cast(nullif(trim(good_units), '') as signed)                          as good_units,
    cast(nullif(trim(first_pass_good), '') as signed)                     as first_pass_good_units,
    str_to_date(start_time, '%d-%m-%Y %H:%i')                             as release_timestamp,
    str_to_date(end_time, '%d-%m-%Y %H:%i')                               as completion_timestamp,
    str_to_date(planned_date, '%d-%b-%y')                                 as planned_completion_date
from {{ source('staging', 'stg_production_system') }}
