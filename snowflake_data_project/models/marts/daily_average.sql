{{ config(materialized='view') }}

-- Initial project rule: at least 80% of local clock hours.

with city_timezones as (
    select column1 as city, column2 as timezone_name
    from values
        ('Tunis', 'Africa/Tunis'), ('Sfax', 'Africa/Tunis'),
        ('Sousse', 'Africa/Tunis'), ('Kairouan', 'Africa/Tunis'),
        ('Bizerte', 'Africa/Tunis'), ('fredericton', 'America/Moncton'),
        ('montreal', 'America/Toronto'), ('tokyo', 'Asia/Tokyo'),
        ('new york', 'America/New_York'),
        ('rio de janeiro', 'America/Sao_Paulo'),
        ('london', 'Europe/London'), ('paris', 'Europe/Paris'),
        ('rome', 'Europe/Rome'), ('madrid', 'Europe/Madrid'),
        ('berlin', 'Europe/Berlin')
),
observations as (
    select city, weather_time_local, temperature, wind_speed
    from {{ ref('stg_weather_data') }}
    where weather_time_local is not null
    qualify row_number() over (
        partition by city, weather_time_local
        order by inserted_at_local desc nulls last, id desc
    ) = 1
),
daily as (
    select
        city,
        to_date(weather_time_local) as date,
        count(*) as observation_count,
        count(temperature) as valid_temperature_count,
        count(distinct case when temperature is not null
            then date_part('hour', weather_time_local) end) as hours_with_readings,
        count(distinct case when temperature is not null
            then floor(date_part('hour', weather_time_local) / 6) end)
            as six_hour_periods_with_readings,
        min(weather_time_local) as first_observation_at,
        max(weather_time_local) as last_observation_at,
        round(avg(temperature), 2) as avg_temperature,
        round(avg(wind_speed), 2) as avg_wind_speed
    from observations
    group by city, to_date(weather_time_local)
),
coverage as (
    select d.*, z.timezone_name,
        -- Coverage of 24 local clock-hour labels, not expected API rows.
        round(100.0 * d.hours_with_readings / 24, 2) as coverage_percentage,
        coalesce(d.date < to_date(convert_timezone(z.timezone_name,
            current_timestamp())), false) as is_finished_day
    from daily d
    left join city_timezones z on d.city = z.city
),
assessed as (
    select *,
        is_finished_day
        and 100.0 * hours_with_readings / 24 >= 80
        and six_hour_periods_with_readings = 4 as is_complete_day
    from coverage
)
select *,
    is_complete_day as use_for_comparison,
    case
        when timezone_name is null then 'Unknown city timezone'
        when not is_finished_day then 'Day not finished'
        when is_complete_day then 'Sufficient coverage'
        else 'Insufficient coverage'
    end as coverage_status
from assessed

