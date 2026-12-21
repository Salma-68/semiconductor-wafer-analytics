select equipment_key, `timestamp`, count(*) as n
from {{ ref('fact_sensor_reading') }}
group by equipment_key, `timestamp` having count(*) > 1
