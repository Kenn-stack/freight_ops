SELECT
    event_id::VARCHAR                    AS event_id,
    load_id::VARCHAR                     AS load_id,
    trip_id::VARCHAR                     AS trip_id,
    UPPER(TRIM(event_type))              AS event_type,
    facility_id::VARCHAR                 AS facility_id,
    scheduled_datetime::TIMESTAMP_NTZ    AS scheduled_datetime,
    actual_datetime::TIMESTAMP_NTZ       AS actual_datetime,
    detention_minutes::INTEGER           AS detention_minutes,
    on_time_flag::BOOLEAN                AS on_time_flag,
    TRIM(location_city)                  AS location_city,
    UPPER(TRIM(location_state))          AS location_state
FROM {{ source('freight_raw', 'DELIVERY_EVENTS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY event_id
    ORDER BY actual_datetime DESC NULLS LAST, scheduled_datetime DESC NULLS LAST
) = 1
