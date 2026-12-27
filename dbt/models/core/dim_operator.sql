-- An operator is ranked when EIA's pseudo-tie note does not name it and at least
-- 90% of the last 12 months' hours have a usable forecast, demand and baseline.
with latest as (select max(hour_utc) as last_hour from {{ ref('fct_forecast_hour') }}),
recent as (
    select
        f.operator_id,
        cast(sum(case when f.is_scored then 1 else 0 end) as double) / ({{ var('window_days') }} * 24.0) as coverage_12m
    from {{ ref('fct_forecast_hour') }} f cross join latest
    where f.hour_utc > latest.last_hour - interval '{{ var('window_days') }} days'
    group by 1
),
size as (
    select operator_id, median(demand_mw) as median_demand_mw
    from {{ ref('fct_forecast_hour') }} where not is_flagged group by 1
),
judged as (
    select
        o.operator_id, o.operator_name as name, o.region, o.timezone,
        s.median_demand_mw,
        coalesce(r.coverage_12m, 0) as coverage_12m,
        case
            when e.reason is not null then e.reason
            when o.retired_on is not null then 'Retired: no longer reports'
            when coalesce(r.coverage_12m, 0) < {{ var('min_coverage') }}
                then 'Fewer than 90% of the last 12 months'' hours can be scored'
        end as exclude_reason
    from {{ ref('operators') }} o
    left join {{ ref('excluded_operators') }} e on e.operator_id = o.operator_id
    left join recent r on r.operator_id = o.operator_id
    left join size s on s.operator_id = o.operator_id
)
select *, exclude_reason is null as is_ranked from judged
