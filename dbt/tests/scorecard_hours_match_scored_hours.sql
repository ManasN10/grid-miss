select s.operator_id, s.n_hours, f.n
from {{ ref('operator_scorecard') }} s
join (
    select operator_id, count(*) as n from {{ ref('fct_forecast_hour') }}
    where is_scored and hour_utc > cast('{{ var("score_start") }}' as timestamp) group by 1
) f on f.operator_id = s.operator_id
where s.score_window = 'since_2019' and s.n_hours <> f.n
