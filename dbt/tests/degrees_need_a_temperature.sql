select * from {{ ref('fct_forecast_hour') }}
where (temp_f is null) <> (hdd is null) or (temp_f is null) <> (cdd is null)
   or (hdd > 0 and cdd > 0)
