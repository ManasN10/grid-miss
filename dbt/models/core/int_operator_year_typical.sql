-- Typical level and hour-to-hour change, per operator and calendar year. The flags
-- use the year before, so a finished year's thresholds never move.
with steps as (
    select
        respondent as operator_id,
        extract(year from hour_utc) as year_utc,
        demand_mw,
        abs(demand_mw - lag(demand_mw) over (partition by respondent order by hour_utc)) as change_mw
    from {{ ref('stg_eia__demand') }}
    where respondent in (select operator_id from {{ ref('operators') }})
),
yearly as (
    select operator_id, year_utc, median(change_mw) as median_change_mw,
        median(case when demand_mw > 0 then demand_mw end) as median_mw, count(change_mw) as n
    from steps group by 1, 2
)
select
    y.operator_id,
    y.year_utc,
    case when p.n >= 1000 and p.median_change_mw > 0 then p.median_change_mw
         else y.median_change_mw end as median_change_mw,
    case when p.n >= 1000 and p.median_mw > 0 then p.median_mw else y.median_mw end as median_mw
from yearly y
left join yearly p on p.operator_id = y.operator_id and p.year_utc = y.year_utc - 1
