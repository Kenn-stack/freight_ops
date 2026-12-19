SELECT
    driver_id::VARCHAR                   AS driver_id,
    month::DATE                          AS month,
    trips_completed::INTEGER             AS trips_completed,
    total_miles::FLOAT                   AS total_miles,
    total_revenue::FLOAT                 AS total_revenue,
    average_mpg::FLOAT                   AS average_mpg,
    total_fuel_gallons::FLOAT            AS total_fuel_gallons,
    on_time_delivery_rate::FLOAT         AS on_time_delivery_rate,
    average_idle_hours::FLOAT            AS average_idle_hours
FROM {{ source('freight_raw', 'DRIVER_MONTHLY_METRICS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY driver_id, month
    ORDER BY month DESC NULLS LAST
) = 1
