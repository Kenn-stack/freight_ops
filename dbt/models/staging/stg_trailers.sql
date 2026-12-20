SELECT
    trailer_id::VARCHAR                     AS trailer_id,
    TRIM(trailer_number)                    AS trailer_number,
    UPPER(TRIM(trailer_type))               AS trailer_type,
    length_feet::INTEGER                    AS length_feet,
    model_year::INTEGER                     AS model_year,
    UPPER(TRIM(vin))                        AS vin,
    acquisition_date::DATE                  AS acquisition_date,
    UPPER(TRIM(status))                     AS status,
    TRIM(current_location)                  AS current_location
FROM {{ source('freight_raw', 'TRAILERS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY trailer_id
    ORDER BY acquisition_date DESC NULLS LAST
) = 1
