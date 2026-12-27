-- Population-weighted temperature. If a station is silent the others are
-- reweighted, and weight_reporting records how much of the weight was present.
select
    m.operator_id,
    w.hour_utc,
    sum(w.temp_f * m.weight) / sum(m.weight) as temp_f,
    sum(m.weight) as weight_reporting,
    max(w.loaded_at) as loaded_at
from {{ ref('ba_station_map') }} m
join {{ ref('stg_ghcnh__hourly') }} w on w.station_id = m.station_id
group by 1, 2
