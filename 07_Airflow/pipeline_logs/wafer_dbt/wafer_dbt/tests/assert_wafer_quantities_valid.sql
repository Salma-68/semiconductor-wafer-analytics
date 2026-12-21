-- Returns violating rows; the test passes when none are returned.
select wafer_id from {{ ref('fact_wafer_production') }}
where units_in <= 0 or good_units < 0 or good_units > units_in or first_pass_good_units < 0 or first_pass_good_units > good_units
