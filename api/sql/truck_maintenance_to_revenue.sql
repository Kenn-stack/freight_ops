SELECT
    tr.truck_id,
    tr.unit_number,
    tr.make,
    tr.model_year,
    tr.home_terminal,
    ROUND(SUM(u.total_revenue)::NUMERIC, 2) AS period_revenue,
    ROUND(SUM(u.maintenance_cost)::NUMERIC, 2) AS period_maintenance_cost,
    ROUND(SUM(u.downtime_hours)::NUMERIC, 1) AS period_downtime_hours,
    ROUND((AVG(u.utilization_rate) * 100)::NUMERIC, 1) AS avg_utilization_pct,
    ROUND((SUM(u.maintenance_cost) / NULLIF(SUM(u.total_revenue), 0) * 100)::NUMERIC, 2) AS maintenance_pct_of_revenue
FROM truck_utilization_metrics u
JOIN trucks tr ON u.truck_id = tr.truck_id
WHERE u.month BETWEEN %(start_month)s AND %(end_month)s
  AND (%(home_terminal)s IS NULL OR tr.home_terminal = %(home_terminal)s)
GROUP BY
    tr.truck_id,
    tr.unit_number,
    tr.make,
    tr.model_year,
    tr.home_terminal
ORDER BY maintenance_pct_of_revenue DESC NULLS LAST
LIMIT %(limit)s;
