-- Recounts gaps from the hours that do have demand, not from the model's own logic.
with present as (
    select operator_id, hour_utc,
        lag(hour_utc) over (partition by operator_id order by hour_utc) as previous_hour
    from {{ ref('fct_forecast_hour') }} where demand_mw is not null
)
select p.operator_id, p.previous_hour, p.hour_utc, f.hour_utc as unflagged_hour
from present p
left join {{ ref('fct_forecast_hour') }} f
    on f.operator_id = p.operator_id and f.hour_utc > p.previous_hour and f.hour_utc < p.hour_utc
where p.hour_utc > p.previous_hour + interval '4 hours'
  and coalesce(f.flag_reason, '') <> 'gap_over_3h'
