"""Configuration for the Freight Ops EL pipeline."""

TABLE_PRIMARY_KEYS = {
    "customers": ["customer_id"],
    "drivers": ["driver_id"],
    "facilities": ["facility_id"],
    "routes": ["route_id"],
    "trailers": ["trailer_id"],
    "trucks": ["truck_id"],
    "loads": ["load_id"],
    "trips": ["trip_id"],
    "delivery_events": ["event_id"],
    "fuel_purchases": ["fuel_purchase_id"],
    "maintenance_records": ["maintenance_id"],
    "safety_incidents": ["incident_id"],
    "driver_monthly_metrics": ["driver_id", "month"],
    "truck_utilization_metrics": ["truck_id", "month"],
}

CHUNK_SIZE = 50_000

