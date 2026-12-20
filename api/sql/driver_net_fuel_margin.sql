WITH driver_rev AS (
    SELECT
        driver_id,
        SUM(total_miles) AS total_miles,
        SUM(total_revenue) AS total_revenue
    FROM driver_monthly_metrics
    WHERE month BETWEEN %(start_month)s AND %(end_month)s
    GROUP BY driver_id
),
driver_fuel AS (
    SELECT
        driver_id,
        SUM(total_cost) AS total_fuel_cost,
        SUM(gallons) AS total_gallons
    FROM fuel_purchases
    WHERE purchase_date::DATE BETWEEN %(start_date)s AND %(end_date)s
    GROUP BY driver_id
)
SELECT
    d.driver_id,
    d.first_name || ' ' || d.last_name AS driver_name,
    d.home_terminal,
    ROUND(dr.total_revenue::NUMERIC, 2) AS total_revenue,
    ROUND(COALESCE(df.total_fuel_cost, 0)::NUMERIC, 2) AS total_fuel_cost,
    ROUND((dr.total_revenue - COALESCE(df.total_fuel_cost, 0))::NUMERIC, 2) AS revenue_after_fuel,
    ROUND((COALESCE(df.total_fuel_cost, 0) / NULLIF(dr.total_revenue, 0) * 100)::NUMERIC, 1) AS fuel_pct_of_revenue,
    ROUND(((dr.total_revenue - COALESCE(df.total_fuel_cost, 0)) / NULLIF(dr.total_miles, 0))::NUMERIC, 2) AS net_rev_per_mile
FROM driver_rev dr
JOIN drivers d ON dr.driver_id = d.driver_id
LEFT JOIN driver_fuel df ON dr.driver_id = df.driver_id
WHERE (%(home_terminal)s IS NULL OR d.home_terminal = %(home_terminal)s)
ORDER BY revenue_after_fuel DESC NULLS LAST
LIMIT %(limit)s;
