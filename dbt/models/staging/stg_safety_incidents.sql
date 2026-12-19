SELECT
    incident_id::VARCHAR                 AS incident_id,
    trip_id::VARCHAR                     AS trip_id,
    truck_id::VARCHAR                    AS truck_id,
    driver_id::VARCHAR                   AS driver_id,
    incident_date::TIMESTAMP_NTZ         AS incident_date,
    UPPER(TRIM(incident_type))           AS incident_type,
    TRIM(location_city)                  AS location_city,
    UPPER(TRIM(location_state))          AS location_state,
    at_fault_flag::BOOLEAN               AS at_fault_flag,
    injury_flag::BOOLEAN                 AS injury_flag,
    vehicle_damage_cost::FLOAT           AS vehicle_damage_cost,
    cargo_damage_cost::FLOAT             AS cargo_damage_cost,
    claim_amount::FLOAT                  AS claim_amount,
    preventable_flag::BOOLEAN            AS preventable_flag,
    TRIM(description)                    AS description
FROM {{ source('freight_raw', 'SAFETY_INCIDENTS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY incident_id
    ORDER BY incident_date DESC NULLS LAST
) = 1
