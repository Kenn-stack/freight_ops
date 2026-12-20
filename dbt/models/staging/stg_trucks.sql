SELECT
    truck_id::VARCHAR                       AS truck_id,
    TRIM(unit_number)                       AS unit_number,
    UPPER(TRIM(make))                       AS make,
    model_year::INTEGER                     AS model_year,
    UPPER(TRIM(vin))                        AS vin,
    acquisition_date::DATE                  AS acquisition_date,
    acquisition_mileage::INTEGER            AS acquisition_mileage,
    UPPER(TRIM(fuel_type))                  AS fuel_type,
    tank_capacity_gallons::FLOAT            AS tank_capacity_gallons,
    UPPER(TRIM(status))                     AS status,
    UPPER(TRIM(home_terminal))              AS home_terminal
FROM {{ source('freight_raw', 'TRUCKS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY truck_id
    ORDER BY acquisition_date DESC NULLS LAST
) = 1
