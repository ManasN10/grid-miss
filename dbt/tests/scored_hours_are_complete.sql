-- AC6: a scored hour has a forecast, a demand and a baseline, and is not flagged.
select * from {{ ref('fct_forecast_hour') }}
where is_scored and (forecast_mw is null or demand_mw is null or naive_mw is null or is_flagged)
