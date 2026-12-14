from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field


class StrictBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CustomerSchema(StrictBase):
    customer_id: str = Field(min_length=1)
    customer_name: str | None = None
    customer_type: str | None = None
    credit_terms_days: int | None = Field(default=None, ge=0)
    primary_freight_type: str | None = None
    account_status: str | None = None
    contract_start_date: date | None = None
    annual_revenue_potential: float | None = Field(default=None, ge=0)


class DriverSchema(StrictBase):
    driver_id: str = Field(min_length=1)
    first_name: str | None = None
    last_name: str | None = None
    hire_date: date | None = None
    termination_date: date | None = None
    license_number: str | None = None
    license_state: str | None = None
    date_of_birth: date | None = None
    home_terminal: str | None = None
    employment_status: str | None = None
    cdl_class: str | None = None
    years_experience: int | None = Field(default=None, ge=0)


class FacilitySchema(StrictBase):
    facility_id: str = Field(min_length=1)
    facility_name: str | None = None
    facility_type: str | None = None
    city: str | None = None
    state: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    dock_doors: int | None = Field(default=None, ge=0)
    operating_hours: str | None = None


class RouteSchema(StrictBase):
    route_id: str = Field(min_length=1)
    origin_city: str | None = None
    origin_state: str | None = None
    destination_city: str | None = None
    destination_state: str | None = None
    typical_distance_miles: float | None = Field(default=None, ge=0)
    base_rate_per_mile: float | None = Field(default=None, ge=0)
    fuel_surcharge_rate: float | None = Field(default=None, ge=0)
    typical_transit_days: float | None = Field(default=None, ge=0)


class TrailerSchema(StrictBase):
    trailer_id: str = Field(min_length=1)
    trailer_number: str | None = None
    trailer_type: str | None = None
    length_feet: int | None = Field(default=None, gt=0)
    model_year: int | None = Field(default=None, ge=1950, le=2030)
    vin: str | None = None
    acquisition_date: date | None = None
    status: str | None = None
    current_location: str | None = None


class TruckSchema(StrictBase):
    truck_id: str = Field(min_length=1)
    unit_number: str | None = None
    make: str | None = None
    model_year: int | None = Field(default=None, ge=1950, le=2030)
    vin: str | None = None
    acquisition_date: date | None = None
    acquisition_mileage: int | None = Field(default=None, ge=0)
    fuel_type: str | None = None
    tank_capacity_gallons: float | None = Field(default=None, gt=0)
    status: str | None = None
    home_terminal: str | None = None


class LoadSchema(StrictBase):
    load_id: str = Field(min_length=1)
    customer_id: str | None = None
    route_id: str | None = None
    load_date: date | None = None
    load_type: str | None = None
    weight_lbs: float | None = Field(default=None, ge=0)
    pieces: int | None = Field(default=None, ge=0)
    revenue: float | None = None
    fuel_surcharge: float | None = Field(default=None, ge=0)
    accessorial_charges: float | None = Field(default=None, ge=0)
    load_status: str | None = None
    booking_type: str | None = None


class TripSchema(StrictBase):
    trip_id: str = Field(min_length=1)
    load_id: str | None = None
    driver_id: str | None = None
    truck_id: str | None = None
    trailer_id: str | None = None
    dispatch_date: date | None = None
    actual_distance_miles: float | None = Field(default=None, ge=0)
    actual_duration_hours: float | None = Field(default=None, ge=0)
    fuel_gallons_used: float | None = Field(default=None, ge=0)
    average_mpg: float | None = Field(default=None, ge=0)
    idle_time_hours: float | None = Field(default=None, ge=0)
    trip_status: str | None = None


class DeliveryEventSchema(StrictBase):
    event_id: str = Field(min_length=1)
    load_id: str | None = None
    trip_id: str | None = None
    event_type: str | None = None
    facility_id: str | None = None
    scheduled_datetime: datetime | None = None
    actual_datetime: datetime | None = None
    detention_minutes: int | None = None
    on_time_flag: bool | None = None
    location_city: str | None = None
    location_state: str | None = None


class FuelPurchaseSchema(StrictBase):
    fuel_purchase_id: str = Field(min_length=1)
    trip_id: str | None = None
    truck_id: str | None = None
    driver_id: str | None = None
    purchase_date: datetime | None = None
    location_city: str | None = None
    location_state: str | None = None
    gallons: float | None = Field(default=None, gt=0)
    price_per_gallon: float | None = Field(default=None, ge=0)
    total_cost: float | None = None
    fuel_card_number: str | None = None


class MaintenanceRecordSchema(StrictBase):
    maintenance_id: str = Field(min_length=1)
    truck_id: str | None = None
    maintenance_date: date | None = None
    maintenance_type: str | None = None
    odometer_reading: int | None = Field(default=None, ge=0)
    labor_hours: float | None = Field(default=None, ge=0)
    labor_cost: float | None = Field(default=None, ge=0)
    parts_cost: float | None = Field(default=None, ge=0)
    total_cost: float | None = Field(default=None, ge=0)
    facility_location: str | None = None
    downtime_hours: float | None = Field(default=None, ge=0)
    service_description: str | None = None


class SafetyIncidentSchema(StrictBase):
    incident_id: str = Field(min_length=1)
    trip_id: str | None = None
    truck_id: str | None = None
    driver_id: str | None = None
    incident_date: datetime | None = None
    incident_type: str | None = None
    location_city: str | None = None
    location_state: str | None = None
    at_fault_flag: bool | None = None
    injury_flag: bool | None = None
    vehicle_damage_cost: float | None = Field(default=None, ge=0)
    cargo_damage_cost: float | None = Field(default=None, ge=0)
    claim_amount: float | None = Field(default=None, ge=0)
    preventable_flag: bool | None = None
    description: str | None = None


class DriverMonthlyMetricSchema(StrictBase):
    driver_id: str = Field(min_length=1)
    month: date
    trips_completed: int | None = Field(default=None, ge=0)
    total_miles: float | None = Field(default=None, ge=0)
    total_revenue: float | None = None
    average_mpg: float | None = Field(default=None, ge=0)
    total_fuel_gallons: float | None = Field(default=None, ge=0)
    on_time_delivery_rate: float | None = Field(default=None, ge=0, le=1)
    average_idle_hours: float | None = Field(default=None, ge=0)


class TruckUtilizationMetricSchema(StrictBase):
    truck_id: str = Field(min_length=1)
    month: date
    trips_completed: int | None = Field(default=None, ge=0)
    total_miles: float | None = Field(default=None, ge=0)
    total_revenue: float | None = None
    average_mpg: float | None = Field(default=None, ge=0)
    maintenance_events: int | None = Field(default=None, ge=0)
    maintenance_cost: float | None = Field(default=None, ge=0)
    downtime_hours: float | None = Field(default=None, ge=0)
    utilization_rate: float | None = Field(default=None)
