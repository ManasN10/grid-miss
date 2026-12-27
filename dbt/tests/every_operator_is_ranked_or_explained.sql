select o.operator_id from {{ ref('dim_operator') }} o
where o.is_ranked <> (o.exclude_reason is null)
   or (o.is_ranked and o.operator_id in (select operator_id from {{ ref('excluded_operators') }}))
