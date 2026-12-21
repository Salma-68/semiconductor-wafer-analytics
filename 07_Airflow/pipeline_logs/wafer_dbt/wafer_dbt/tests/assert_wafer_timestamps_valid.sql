select wafer_id from {{ ref('fact_wafer_production') }}
where completion_timestamp < release_timestamp or cycle_minutes <= 0
