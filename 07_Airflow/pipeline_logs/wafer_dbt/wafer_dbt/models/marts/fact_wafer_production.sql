{{ config(post_hook=["{{ create_index(this, 'wafer_id') }}", "{{ create_index(this, 'lot_id') }}"]) }}
select wafer_id, lot_id, date_key, product_key, equipment_key, units_in, good_units, first_pass_good_units,
       cycle_minutes, release_timestamp, completion_timestamp, planned_completion_date
from {{ ref('int_wafer_clean') }}
