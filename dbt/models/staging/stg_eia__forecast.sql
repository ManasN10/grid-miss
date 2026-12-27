select respondent, period_utc as hour_utc, value_mw as forecast_mw, loaded_at
from {{ source('raw', 'raw_eia') }}
where type = 'DF'
qualify row_number() over (partition by respondent, period_utc order by loaded_at desc) = 1
