SELECT
    customer_id::VARCHAR                    AS customer_id,
    TRIM(customer_name)                     AS customer_name,
    UPPER(TRIM(customer_type))              AS customer_type,
    credit_terms_days::INTEGER              AS credit_terms_days,
    UPPER(TRIM(primary_freight_type))       AS primary_freight_type,
    UPPER(TRIM(account_status))             AS account_status,
    contract_start_date::DATE               AS contract_start_date,
    annual_revenue_potential::FLOAT         AS annual_revenue_potential
FROM {{ source('freight_raw', 'CUSTOMERS') }}
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY contract_start_date DESC NULLS LAST
) = 1
