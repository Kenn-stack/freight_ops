SELECT
    t.trip_id,
    t.load_id,
    l.customer_id,
    l.route_id,
    t.driver_id,
    t.truck_id,
    t.trailer_id,
    t.dispatch_date,
    l.load_date,
    l.load_type,
    l.booking_type,
    l.load_status,
    t.trip_status,
    l.weight_lbs,
    l.pieces,
    l.revenue,
    l.fuel_surcharge,
    l.accessorial_charges,
    COALESCE(l.revenue, 0) + COALESCE(l.fuel_surcharge, 0) + COALESCE(l.accessorial_charges, 0) AS total_load_revenue,
    t.actual_distance_miles,
    t.actual_duration_hours,
    t.fuel_gallons_used,
    t.average_mpg,
    t.idle_time_hours
FROM {{ ref('stg_trips') }} AS t
LEFT JOIN {{ ref('stg_loads') }} AS l
    ON t.load_id = l.load_id
