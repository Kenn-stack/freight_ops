SELECT
    load_id::VARCHAR                     AS load_id,
    customer_id::VARCHAR                 AS customer_id,
    route_id::VARCHAR                    AS route_id,
    load_date::DATE                      AS load_date,
    UPPER(TRIM(load_type))               AS load_type,
    weight_lbs::FLOAT                    AS weight_lbs,
    pieces::INTEGER                      AS pieces,
    revenue::FLOAT                       AS revenue,
    fuel_surcharge::FLOAT                AS fuel_surcharge,
    accessorial_charges::FLOAT           AS accessorial_charges,
    UPPER(TRIM(load_status))             AS load_status,
    UPPER(TRIM(booking_type))            AS booking_type
FROM {{ source('freight_raw', 'LOADS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY load_id
    ORDER BY load_date DESC NULLS LAST
) = 1
