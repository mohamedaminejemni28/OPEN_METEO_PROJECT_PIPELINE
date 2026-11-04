-- No duplicate city/day rows or invalid coverage values.
select city, date
from {{ ref('daily_average') }}
group by city, date
having count(*) <> 1
union all
select city, date
from {{ ref('daily_average') }}
where city is null or date is null or timezone_name is null
   or hours_with_readings not between 0 and 24
   or coverage_percentage not between 0 and 100
   or valid_temperature_count > observation_count
   or hours_with_readings > valid_temperature_count
   or (use_for_comparison and (
       not is_finished_day or six_hour_periods_with_readings <> 4
       or avg_temperature is null))
