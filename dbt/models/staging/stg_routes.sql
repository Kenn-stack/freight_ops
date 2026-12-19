SELECT
    route_id::VARCHAR                       AS route_id,
    TRIM(origin_city)                       AS origin_city,
    UPPER(TRIM(origin_state))               AS origin_state,
    TRIM(destination_city)                  AS destination_city,
    UPPER(TRIM(destination_state))          AS destination_state,
    typical_distance_miles::FLOAT           AS typical_distance_miles,
    base_rate_per_mile::FLOAT               AS base_rate_per_mile,
    fuel_surcharge_rate::FLOAT              AS fuel_surcharge_rate,
    typical_transit_days::FLOAT             AS typical_transit_days
FROM {{ source('freight_raw', 'ROUTES') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY route_id
    ORDER BY typical_distance_miles DESC NULLS LAST
) = 1
