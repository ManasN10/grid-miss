-- Last 12 months are too few hours for the extremes, so this uses every year.
with banded as (
    select
        f.*,
        case
            when temp_f < 20 then '1: below 20F'
            when temp_f < 35 then '2: 20 to 35F'
            when temp_f < 50 then '3: 35 to 50F'
            when temp_f < 65 then '4: 50 to 65F'
            when temp_f < 80 then '5: 65 to 80F'
            when temp_f < 95 then '6: 80 to 95F'
            else '7: 95F and above'
        end as band
    from {{ ref('fct_forecast_hour') }} f
    where is_scored and temp_f is not null
)
select
    b.operator_id, b.band,
    count(*) as n_hours,
    sum(abs(b.error_mw)) / sum(b.demand_mw) as wape,
    sum(b.error_mw) / sum(b.demand_mw) as bias_pct
from banded b
join {{ ref('dim_operator') }} o on o.operator_id = b.operator_id and o.is_ranked
group by 1, 2
