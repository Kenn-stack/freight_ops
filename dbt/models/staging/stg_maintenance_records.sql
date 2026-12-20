SELECT
    maintenance_id::VARCHAR              AS maintenance_id,
    truck_id::VARCHAR                    AS truck_id,
    maintenance_date::DATE               AS maintenance_date,
    UPPER(TRIM(maintenance_type))        AS maintenance_type,
    odometer_reading::INTEGER            AS odometer_reading,
    labor_hours::FLOAT                   AS labor_hours,
    labor_cost::FLOAT                    AS labor_cost,
    parts_cost::FLOAT                    AS parts_cost,
    total_cost::FLOAT                    AS total_cost,
    TRIM(facility_location)              AS facility_location,
    downtime_hours::FLOAT                AS downtime_hours,
    TRIM(service_description)            AS service_description
FROM {{ source('freight_raw', 'MAINTENANCE_RECORDS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY maintenance_id
    ORDER BY maintenance_date DESC NULLS LAST
) = 1
