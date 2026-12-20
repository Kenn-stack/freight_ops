SELECT
    truck_id::VARCHAR                    AS truck_id,
    month::DATE                          AS month,
    trips_completed::INTEGER             AS trips_completed,
    total_miles::FLOAT                   AS total_miles,
    total_revenue::FLOAT                 AS total_revenue,
    average_mpg::FLOAT                   AS average_mpg,
    maintenance_events::INTEGER          AS maintenance_events,
    maintenance_cost::FLOAT              AS maintenance_cost,
    downtime_hours::FLOAT                AS downtime_hours,
    utilization_rate::FLOAT              AS utilization_rate
FROM {{ source('freight_raw', 'TRUCK_UTILIZATION_METRICS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY truck_id, month
    ORDER BY month DESC NULLS LAST
) = 1
