select operator_id, hour_utc from {{ ref('fct_forecast_hour') }}
group by 1, 2 having count(*) > 1
