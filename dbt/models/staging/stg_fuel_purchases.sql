SELECT
    fuel_purchase_id::VARCHAR            AS fuel_purchase_id,
    trip_id::VARCHAR                     AS trip_id,
    truck_id::VARCHAR                    AS truck_id,
    driver_id::VARCHAR                   AS driver_id,
    purchase_date::TIMESTAMP_NTZ         AS purchase_date,
    TRIM(location_city)                  AS location_city,
    UPPER(TRIM(location_state))          AS location_state,
    gallons::FLOAT                       AS gallons,
    price_per_gallon::FLOAT              AS price_per_gallon,
    total_cost::FLOAT                    AS total_cost,
    TRIM(fuel_card_number)               AS fuel_card_number
FROM {{ source('freight_raw', 'FUEL_PURCHASES') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY fuel_purchase_id
    ORDER BY purchase_date DESC NULLS LAST
) = 1
