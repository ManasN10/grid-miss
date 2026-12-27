{{ config(materialized='incremental', unique_key=['operator_id', 'hour_utc']) }}
{#
  Incremental runs redo every hour from two days before the oldest change
  onward. They read 15 more days, because the naive forecast looks back a week
  and the run-length flags look at neighbouring hours.
#}
with
{% if is_incremental() %}
changed as (
    select min(t) as t from (
        select min(period_utc) as t from {{ source('raw', 'raw_eia') }}
        where loaded_at > (select max(loaded_at) from {{ this }})
        union all
        select min(obs_utc) from {{ source('raw', 'raw_ghcnh') }}
        where loaded_at > (select max(loaded_at) from {{ this }})
    ) x
),
{% endif %}
demand as (
    select d.* from {{ ref('stg_eia__demand') }} d
    join {{ ref('operators') }} o on o.operator_id = d.respondent
),
span as (
    select respondent as operator_id, min(hour_utc) as first_hour, max(hour_utc) as last_hour
    from demand where demand_mw is not null group by 1
),
hours as (
    select
        s.operator_id, h.hour_utc, d.demand_mw, f.forecast_mw,
        d.loaded_at as d_loaded, f.loaded_at as f_loaded
    from span s
    join {{ ref('dim_hour') }} h on h.hour_utc between s.first_hour and s.last_hour
    left join demand d on d.respondent = s.operator_id and d.hour_utc = h.hour_utc
    left join {{ ref('stg_eia__forecast') }} f
        on f.respondent = s.operator_id and f.hour_utc = h.hour_utc
    {% if is_incremental() %}
    where h.hour_utc >= (select t from changed) - interval '17 days'
    {% endif %}
),
marked as (
    select
        h.*,
        abs(demand_mw - lag(demand_mw) over (partition by h.operator_id order by hour_utc))
            as change_mw,
        c.median_change_mw, c.median_mw,
        case when demand_mw is null then 1 else 0 end as is_missing,
        case when forecast_mw = demand_mw then 1 else 0 end as is_equal
    from hours h
    left join {{ ref('int_operator_year_typical') }} c
        on c.operator_id = h.operator_id and c.year_utc = extract(year from h.hour_utc)
),
runs as (
    select
        *,
        sum(1 - is_missing) over (
            partition by operator_id order by hour_utc rows unbounded preceding) as missing_run,
        sum(1 - is_equal) over (
            partition by operator_id order by hour_utc rows unbounded preceding) as equal_run
    from marked
),
sized as (
    select
        *,
        sum(is_missing) over (partition by operator_id, missing_run) as missing_len,
        sum(is_equal) over (partition by operator_id, equal_run) as equal_len
    from runs
),
flagged as (
    select
        *,
        case
            when is_missing = 1 and missing_len > 3 then 'gap_over_3h'
            when demand_mw <= 0 then 'demand_not_positive'
            -- No real grid runs at 4 times or a fifth of its own usual load. The jump
            -- rule alone misses the middle hours of a spike that lasts several hours.
            when demand_mw > 4 * median_mw or demand_mw < 0.2 * median_mw
                then 'demand_implausible'
            when change_mw > 5 * median_change_mw then 'demand_jump'
            when is_equal = 1 and equal_len >= 24 then 'forecast_equals_demand_24h'
            when forecast_mw <= 0 then 'forecast_not_positive'
            when forecast_mw > 4 * median_mw or forecast_mw < 0.2 * median_mw
                then 'forecast_implausible'
        end as flag_reason
    from sized
),
scored as (
    select
        f.*,
        -- A bad forecast a week ago does not spoil that hour's demand.
        case when n.flag_reason is null
                or n.flag_reason in ('forecast_not_positive', 'forecast_implausible')
             then n.demand_mw end as naive_mw
    from flagged f
    left join flagged n
        on n.operator_id = f.operator_id and n.hour_utc = f.hour_utc - interval '7 days'
),
localized as (
    select
        s.*,
        {{ utc_to_local("s.hour_utc - interval '1 hour'", 'o.timezone') }} as started_local
    from scored s
    join {{ ref('operators') }} o on o.operator_id = s.operator_id
)
select
    l.operator_id,
    l.hour_utc,
    l.demand_mw,
    l.forecast_mw,
    l.naive_mw,
    l.forecast_mw - l.demand_mw as error_mw,
    case when l.demand_mw > 0 then abs(l.forecast_mw - l.demand_mw) / l.demand_mw end
        as abs_pct_error,
    w.temp_f,
    -- Not greatest(): DuckDB skips nulls in it, and a missing reading is not 65F.
    case when w.temp_f < 65 then 65 - w.temp_f when w.temp_f >= 65 then 0 end as hdd,
    case when w.temp_f > 65 then w.temp_f - 65 when w.temp_f <= 65 then 0 end as cdd,
    w.weight_reporting as weather_weight,
    cast(l.started_local as date) as date_local,
    {{ hour_of_week('l.started_local') }} as hour_of_week_local,
    hol.holiday_date is not null as is_us_holiday,
    l.flag_reason is not null as is_flagged,
    l.flag_reason,
    l.flag_reason is null and l.demand_mw is not null and l.forecast_mw is not null
        and l.naive_mw is not null as is_scored,
    greatest(
        coalesce(l.d_loaded, timestamp '2000-01-01'),
        coalesce(l.f_loaded, timestamp '2000-01-01'),
        coalesce(w.loaded_at, timestamp '2000-01-01')) as loaded_at
from localized l
left join {{ ref('int_operator_weather') }} w
    on w.operator_id = l.operator_id and w.hour_utc = l.hour_utc
left join (select distinct holiday_date from {{ ref('us_holidays') }}) hol
    on hol.holiday_date = cast(l.started_local as date)
{% if is_incremental() %}
where l.hour_utc >= (select t from changed) - interval '2 days'
{% endif %}
