WITH customer_rev AS (
    SELECT
        customer_id,
        COUNT(*) AS completed_loads,
        SUM(revenue) AS base_revenue,
        SUM(COALESCE(fuel_surcharge, 0) + COALESCE(accessorial_charges, 0)) AS surcharge_and_accessorials,
        SUM(revenue + COALESCE(fuel_surcharge, 0) + COALESCE(accessorial_charges, 0)) AS gross_revenue
    FROM loads
    WHERE load_date BETWEEN %(start_date)s AND %(end_date)s
      AND load_status = 'Completed'
    GROUP BY customer_id
),
customer_events AS (
    SELECT
        l.customer_id,
        AVG(de.detention_minutes) AS avg_detention_mins,
        AVG(CASE WHEN UPPER(de.on_time_flag::VARCHAR) = 'TRUE' THEN 1.0 ELSE 0.0 END) AS on_time_rate
    FROM delivery_events de
    JOIN loads l ON de.load_id = l.load_id
    WHERE l.load_date BETWEEN %(start_date)s AND %(end_date)s
      AND l.load_status = 'Completed'
    GROUP BY l.customer_id
)
SELECT
    c.customer_id,
    c.customer_name,
    c.customer_type,
    c.primary_freight_type,
    cr.completed_loads,
    ROUND(cr.gross_revenue::NUMERIC, 2) AS gross_revenue,
    ROUND((cr.surcharge_and_accessorials / NULLIF(cr.gross_revenue, 0) * 100)::NUMERIC, 1) AS add_on_pct_of_revenue,
    ROUND(COALESCE(ce.avg_detention_mins, 0)::NUMERIC, 1) AS avg_detention_mins,
    ROUND((COALESCE(ce.on_time_rate, 0) * 100)::NUMERIC, 1) AS on_time_pct
FROM customer_rev cr
JOIN customers c ON cr.customer_id = c.customer_id
LEFT JOIN customer_events ce ON cr.customer_id = ce.customer_id
WHERE (%(customer_type)s IS NULL OR c.customer_type = %(customer_type)s)
ORDER BY cr.gross_revenue DESC NULLS LAST
LIMIT %(limit)s;
