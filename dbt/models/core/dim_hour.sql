-- Every hour that any respondent reported. Stamps are hour-ending UTC, so the
-- hour stamped 00:00 belongs to the day before.
with hours as (select distinct hour_utc from {{ ref('stg_eia__demand') }}),
dated as (
    select hour_utc, hour_utc - interval '1 hour' as started_utc from hours
)
select
    d.hour_utc,
    cast(d.started_utc as date) as date_utc,
    h.holiday_date is not null as is_us_holiday,
    {{ hour_of_week('d.started_utc') }} as hour_of_week
from dated d
left join (select distinct holiday_date from {{ ref('us_holidays') }}) h
    on h.holiday_date = cast(d.started_utc as date)
