select * from {{ ref('fct_forecast_hour') }} where demand_mw <= 0 and not is_flagged
