{{ config(materialized='view') }}

SELECT
    city,
    CAST(weather_time_local AS DATE) AS weather_date,
    COUNT(*) AS record_count,
    COUNT(temperature) AS valid_temperature_count,

    COUNT(DISTINCT 
        CASE
        
                WHEN temperature IS NOT NULL
                THEN DATE_PART('hour', weather_time_local)  
        
        END) 
        
        AS hours_with_readings,

    ROUND(
        100.0 * COUNT(DISTINCT CASE
            WHEN temperature IS NOT NULL
            THEN DATE_PART('hour', weather_time_local)
        END) / 24,  2 ) AS coverage_percentage,

    ROUND(AVG(temperature), 2) AS avg_temperature,

    CASE
        WHEN AVG(temperature) > 20 THEN 'hot'
        WHEN AVG(temperature) >= 10 THEN 'warm'
        WHEN AVG(temperature) < 10 THEN 'cold'
        ELSE 'No temperature data'
    END AS temperature_category

FROM {{ ref('stg_weather_data') }}
WHERE weather_time_local IS NOT NULL

GROUP BY
    city,
    CAST(weather_time_local AS DATE)