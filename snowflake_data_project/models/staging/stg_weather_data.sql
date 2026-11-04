{{ config(
    materialized='view',
    unique_key='id'
) }}

WITH source AS
(
    SELECT *
    FROM {{ source('raw_data', 'RAW_WEATHER_DATA') }}
    WHERE city IN ('Tunis', 'Sfax', 'Sousse', 'Kairouan', 'Bizerte', 'fredericton', 'montreal','tokyo','new york','rio de janeiro','london','paris','rome','madrid','berlin')
),

de_dup AS /* another CTE called de_dup*/
(
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY city, time
            ORDER BY inserted_at
        ) AS rn
    FROM source
)

SELECT
    id,
    city,
    temperature,
    weather_description,
    wind_speed,
    time AS weather_time_local,

    DATEADD(hour, utc_offset, inserted_at) AS inserted_at_local
    -- CREATE NEW COLUMN jemni (10, 11, 12, ...)
FROM de_dup
WHERE rn = 1
