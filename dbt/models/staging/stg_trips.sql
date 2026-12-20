SELECT
    trip_id::VARCHAR                     AS trip_id,
    load_id::VARCHAR                     AS load_id,
    driver_id::VARCHAR                   AS driver_id,
    truck_id::VARCHAR                    AS truck_id,
    trailer_id::VARCHAR                  AS trailer_id,
    dispatch_date::DATE                  AS dispatch_date,
    actual_distance_miles::FLOAT         AS actual_distance_miles,
    actual_duration_hours::FLOAT         AS actual_duration_hours,
    fuel_gallons_used::FLOAT             AS fuel_gallons_used,
    average_mpg::FLOAT                   AS average_mpg,
    idle_time_hours::FLOAT               AS idle_time_hours,
    UPPER(TRIM(trip_status))             AS trip_status
FROM {{ source('freight_raw', 'TRIPS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY trip_id
    ORDER BY dispatch_date DESC NULLS LAST
) = 1
