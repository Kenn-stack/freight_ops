SELECT
    load_id,
    trip_id,
    COUNT(*)                                                AS total_events,
    COUNT_IF(on_time_flag = TRUE)                           AS on_time_events,
    COALESCE(SUM(detention_minutes), 0)                     AS total_detention_minutes,
    MIN(scheduled_datetime)                                 AS first_scheduled_at,
    MAX(actual_datetime)                                    AS last_actual_at
FROM {{ ref('stg_delivery_events') }}
GROUP BY load_id, trip_id
