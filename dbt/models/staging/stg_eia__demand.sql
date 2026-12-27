select respondent, period_utc as hour_utc, value_mw as demand_mw, loaded_at
from {{ source('raw', 'raw_eia') }}
where type = 'D'
qualify row_number() over (partition by respondent, period_utc order by loaded_at desc) = 1
