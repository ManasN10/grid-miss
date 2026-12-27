-- One temperature per station and hour, from observations that passed NOAA's checks.
with latest as (
    select station_id, obs_utc, temp_c, quality_code, loaded_at
    from {{ source('raw', 'raw_ghcnh') }}
    qualify row_number() over (
        partition by station_id, obs_utc, report_type order by loaded_at desc) = 1
)
select
    station_id,
    {{ hour_ending('obs_utc') }} as hour_utc,
    avg(temp_c) * 9 / 5 + 32 as temp_f,
    count(*) as n_obs,
    max(loaded_at) as loaded_at
from latest
where (quality_code is null
       or quality_code in ('0', '1', '4', '5', '9', 'A', 'U', 'P', 'I', 'M', 'R'))
  -- Some values marked as passed are impossible, such as 360C. These bounds are
  -- the lowest and highest temperatures ever recorded in the Lower 48.
  and temp_c between -57 and 57
group by 1, 2
