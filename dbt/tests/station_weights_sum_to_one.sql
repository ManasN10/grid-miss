select operator_id, sum(weight) as total, count(*) as n from {{ ref('ba_station_map') }}
group by 1 having abs(sum(weight) - 1) > 0.00001 or count(*) > 5
