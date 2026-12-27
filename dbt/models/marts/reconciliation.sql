-- The sum of reported operator demand against EIA's own regional and U.S. totals.
-- Only hours with an EIA total count, and a day needs all 24 of them.
with ops as (
    select o.region, d.hour_utc, d.demand_mw
    from {{ ref('stg_eia__demand') }} d
    join {{ ref('operators') }} o on o.operator_id = d.respondent
    where d.demand_mw is not null
),
summed as (
    select region, hour_utc, sum(demand_mw) as mw from ops group by 1, 2
    union all
    select 'US48', hour_utc, sum(demand_mw) from ops group by 2
),
daily as (
    select
        h.date_utc, s.region,
        sum(s.mw) as sum_operators_mwh,
        sum(t.demand_mw) as eia_total_mwh,
        count(*) as n_hours
    from summed s
    join {{ ref('stg_eia__demand') }} t
        on t.respondent = s.region and t.hour_utc = s.hour_utc and t.demand_mw is not null
    join {{ ref('dim_hour') }} h on h.hour_utc = s.hour_utc
    group by 1, 2
)
select
    date_utc, region, sum_operators_mwh, eia_total_mwh,
    100 * (sum_operators_mwh - eia_total_mwh) / nullif(eia_total_mwh, 0) as diff_pct
from daily
where n_hours = 24
