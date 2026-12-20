SELECT
    driver_id::VARCHAR                      AS driver_id,
    TRIM(first_name)                        AS first_name,
    TRIM(last_name)                         AS last_name,
    hire_date::DATE                         AS hire_date,
    termination_date::DATE                  AS termination_date,
    TRIM(license_number)                    AS license_number,
    UPPER(TRIM(license_state))              AS license_state,
    date_of_birth::DATE                     AS date_of_birth,
    UPPER(TRIM(home_terminal))              AS home_terminal,
    UPPER(TRIM(employment_status))          AS employment_status,
    UPPER(TRIM(cdl_class))                  AS cdl_class,
    years_experience::INTEGER               AS years_experience
FROM {{ source('freight_raw', 'DRIVERS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY driver_id
    ORDER BY termination_date DESC NULLS LAST, hire_date DESC NULLS LAST
) = 1
