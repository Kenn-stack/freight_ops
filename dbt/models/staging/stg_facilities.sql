SELECT
    facility_id::VARCHAR                    AS facility_id,
    TRIM(facility_name)                     AS facility_name,
    UPPER(TRIM(facility_type))              AS facility_type,
    TRIM(city)                              AS city,
    UPPER(TRIM(state))                      AS state,
    latitude::FLOAT                         AS latitude,
    longitude::FLOAT                        AS longitude,
    dock_doors::INTEGER                     AS dock_doors,
    TRIM(operating_hours)                   AS operating_hours
FROM {{ source('freight_raw', 'FACILITIES') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY facility_id
    ORDER BY facility_name NULLS LAST
) = 1
