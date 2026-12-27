-- Every sum uses scored hours only, so forecast and naive face the same hours.
with latest as (select max(hour_utc) as last_hour from {{ ref('fct_forecast_hour') }}),
windows as (
    select 'last_12_months' as score_window, last_hour - interval '{{ var('window_days') }} days' as after_hour
    from latest
    union all
    select 'since_2019', cast('{{ var("score_start") }}' as timestamp) from latest
),
weekly as (
    select
        w.score_window, f.operator_id, date_trunc('week', f.hour_utc) as week_start,
        count(*) as n_hours,
        sum(abs(f.error_mw)) as abs_error,
        sum(abs(f.naive_mw - f.demand_mw)) as naive_error,
        sum(f.error_mw) as net_error,
        sum(f.demand_mw) as demand,
        sum(f.abs_pct_error) as pct_error
    from {{ ref('fct_forecast_hour') }} f
    join windows w on f.hour_utc > w.after_hour
    where f.is_scored
    group by 1, 2, 3
),
numbered as (
    select
        *,
        row_number() over (partition by score_window, operator_id order by week_start) - 1 as week_no,
        count(*) over (partition by score_window, operator_id) as n_weeks
    from weekly
),
picks as (
    select n.score_window, n.operator_id, d.draw, cast(floor(d.u * n.n_weeks) as integer) as week_no
    from (select distinct score_window, operator_id, n_weeks from numbered) n
    join {{ source('raw', 'bootstrap_draws') }} d on d.slot < n.n_weeks
),
resampled as (
    select
        p.score_window, p.operator_id, p.draw,
        1 - sum(n.abs_error) / nullif(sum(n.naive_error), 0) as skill
    from picks p
    join numbered n
        on n.score_window = p.score_window and n.operator_id = p.operator_id
        and n.week_no = p.week_no
    group by 1, 2, 3
),
intervals as (
    select
        score_window, operator_id,
        percentile_cont(0.025) within group (order by skill) as skill_lo,
        percentile_cont(0.975) within group (order by skill) as skill_hi
    from resampled group by 1, 2
),
scores as (
    select
        score_window, operator_id,
        sum(n_hours) as n_hours,
        sum(abs_error) / sum(n_hours) as mae_mw,
        sum(abs_error) / sum(demand) as wape,
        sum(pct_error) / sum(n_hours) as mape,
        sum(net_error) / sum(demand) as bias_pct,
        1 - sum(abs_error) / nullif(sum(naive_error), 0) as skill_vs_naive
    from weekly group by 1, 2
)
select
    s.operator_id, s.score_window, s.n_hours, s.mae_mw, s.wape, s.mape, s.bias_pct,
    s.skill_vs_naive, i.skill_lo, i.skill_hi,
    case when o.is_ranked then
        rank() over (
            partition by s.score_window, o.is_ranked order by s.skill_vs_naive desc)
    end as skill_rank
from scores s
join intervals i on i.score_window = s.score_window and i.operator_id = s.operator_id
join {{ ref('dim_operator') }} o on o.operator_id = s.operator_id
