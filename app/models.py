from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )


class Customer(TimestampMixin, Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String, primary_key=True)
    customer_name: Mapped[str | None] = mapped_column(String, nullable=True)
    customer_type: Mapped[str | None] = mapped_column(String, nullable=True)
    credit_terms_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    primary_freight_type: Mapped[str | None] = mapped_column(String, nullable=True)
    account_status: Mapped[str | None] = mapped_column(String, nullable=True)
    contract_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    annual_revenue_potential: Mapped[float | None] = mapped_column(Float, nullable=True)


class Driver(TimestampMixin, Base):
    __tablename__ = "drivers"

    driver_id: Mapped[str] = mapped_column(String, primary_key=True)
    first_name: Mapped[str | None] = mapped_column(String, nullable=True)
    last_name: Mapped[str | None] = mapped_column(String, nullable=True)
    hire_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    license_number: Mapped[str | None] = mapped_column(String, nullable=True)
    license_state: Mapped[str | None] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    home_terminal: Mapped[str | None] = mapped_column(String, nullable=True)
    employment_status: Mapped[str | None] = mapped_column(String, nullable=True)
    cdl_class: Mapped[str | None] = mapped_column(String, nullable=True)
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Facility(TimestampMixin, Base):
    __tablename__ = "facilities"

    facility_id: Mapped[str] = mapped_column(String, primary_key=True)
    facility_name: Mapped[str | None] = mapped_column(String, nullable=True)
    facility_type: Mapped[str | None] = mapped_column(String, nullable=True)
    city: Mapped[str | None] = mapped_column(String, nullable=True)
    state: Mapped[str | None] = mapped_column(String, nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    dock_doors: Mapped[int | None] = mapped_column(Integer, nullable=True)
    operating_hours: Mapped[str | None] = mapped_column(String, nullable=True)


class Route(TimestampMixin, Base):
    __tablename__ = "routes"

    route_id: Mapped[str] = mapped_column(String, primary_key=True)
    origin_city: Mapped[str | None] = mapped_column(String, nullable=True)
    origin_state: Mapped[str | None] = mapped_column(String, nullable=True)
    destination_city: Mapped[str | None] = mapped_column(String, nullable=True)
    destination_state: Mapped[str | None] = mapped_column(String, nullable=True)
    typical_distance_miles: Mapped[float | None] = mapped_column(Float, nullable=True)
    base_rate_per_mile: Mapped[float | None] = mapped_column(Float, nullable=True)
    fuel_surcharge_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    typical_transit_days: Mapped[float | None] = mapped_column(Float, nullable=True)


class Trailer(TimestampMixin, Base):
    __tablename__ = "trailers"

    trailer_id: Mapped[str] = mapped_column(String, primary_key=True)
    trailer_number: Mapped[str | None] = mapped_column(String, nullable=True)
    trailer_type: Mapped[str | None] = mapped_column(String, nullable=True)
    length_feet: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vin: Mapped[str | None] = mapped_column(String, nullable=True)
    acquisition_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    current_location: Mapped[str | None] = mapped_column(String, nullable=True)


class Truck(TimestampMixin, Base):
    __tablename__ = "trucks"

    truck_id: Mapped[str] = mapped_column(String, primary_key=True)
    unit_number: Mapped[str | None] = mapped_column(String, nullable=True)
    make: Mapped[str | None] = mapped_column(String, nullable=True)
    model_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vin: Mapped[str | None] = mapped_column(String, nullable=True)
    acquisition_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    acquisition_mileage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fuel_type: Mapped[str | None] = mapped_column(String, nullable=True)
    tank_capacity_gallons: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    home_terminal: Mapped[str | None] = mapped_column(String, nullable=True)


class Load(TimestampMixin, Base):
    __tablename__ = "loads"

    load_id: Mapped[str] = mapped_column(String, primary_key=True)
    customer_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("customers.customer_id"), nullable=True
    )
    route_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("routes.route_id"), nullable=True
    )
    load_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    load_type: Mapped[str | None] = mapped_column(String, nullable=True)
    weight_lbs: Mapped[float | None] = mapped_column(Float, nullable=True)
    pieces: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    fuel_surcharge: Mapped[float | None] = mapped_column(Float, nullable=True)
    accessorial_charges: Mapped[float | None] = mapped_column(Float, nullable=True)
    load_status: Mapped[str | None] = mapped_column(String, nullable=True)
    booking_type: Mapped[str | None] = mapped_column(String, nullable=True)


class Trip(TimestampMixin, Base):
    __tablename__ = "trips"

    trip_id: Mapped[str] = mapped_column(String, primary_key=True)
    load_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("loads.load_id"), nullable=True
    )
    driver_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("drivers.driver_id"), nullable=True
    )
    truck_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trucks.truck_id"), nullable=True
    )
    trailer_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trailers.trailer_id"), nullable=True
    )
    dispatch_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_distance_miles: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_duration_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    fuel_gallons_used: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_mpg: Mapped[float | None] = mapped_column(Float, nullable=True)
    idle_time_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    trip_status: Mapped[str | None] = mapped_column(String, nullable=True)


class DeliveryEvent(TimestampMixin, Base):
    __tablename__ = "delivery_events"

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    load_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("loads.load_id"), nullable=True
    )
    trip_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trips.trip_id"), nullable=True
    )
    event_type: Mapped[str | None] = mapped_column(String, nullable=True)
    facility_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("facilities.facility_id"), nullable=True
    )
    scheduled_datetime: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    actual_datetime: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    detention_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    on_time_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    location_city: Mapped[str | None] = mapped_column(String, nullable=True)
    location_state: Mapped[str | None] = mapped_column(String, nullable=True)


class FuelPurchase(TimestampMixin, Base):
    __tablename__ = "fuel_purchases"

    fuel_purchase_id: Mapped[str] = mapped_column(String, primary_key=True)
    trip_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trips.trip_id"), nullable=True
    )
    truck_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trucks.truck_id"), nullable=True
    )
    driver_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("drivers.driver_id"), nullable=True
    )
    purchase_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    location_city: Mapped[str | None] = mapped_column(String, nullable=True)
    location_state: Mapped[str | None] = mapped_column(String, nullable=True)
    gallons: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_per_gallon: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    fuel_card_number: Mapped[str | None] = mapped_column(String, nullable=True)


class MaintenanceRecord(TimestampMixin, Base):
    __tablename__ = "maintenance_records"

    maintenance_id: Mapped[str] = mapped_column(String, primary_key=True)
    truck_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trucks.truck_id"), nullable=True
    )
    maintenance_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    maintenance_type: Mapped[str | None] = mapped_column(String, nullable=True)
    odometer_reading: Mapped[int | None] = mapped_column(Integer, nullable=True)
    labor_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    labor_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    parts_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    facility_location: Mapped[str | None] = mapped_column(String, nullable=True)
    downtime_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    service_description: Mapped[str | None] = mapped_column(String, nullable=True)


class SafetyIncident(TimestampMixin, Base):
    __tablename__ = "safety_incidents"

    incident_id: Mapped[str] = mapped_column(String, primary_key=True)
    trip_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trips.trip_id"), nullable=True
    )
    truck_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("trucks.truck_id"), nullable=True
    )
    driver_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("drivers.driver_id"), nullable=True
    )
    incident_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    incident_type: Mapped[str | None] = mapped_column(String, nullable=True)
    location_city: Mapped[str | None] = mapped_column(String, nullable=True)
    location_state: Mapped[str | None] = mapped_column(String, nullable=True)
    at_fault_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    injury_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    vehicle_damage_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    cargo_damage_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    claim_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    preventable_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    description: Mapped[str | None] = mapped_column(String, nullable=True)


class DriverMonthlyMetric(TimestampMixin, Base):
    __tablename__ = "driver_monthly_metrics"

    driver_id: Mapped[str] = mapped_column(
        String, ForeignKey("drivers.driver_id"), primary_key=True
    )
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    trips_completed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_miles: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_mpg: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_fuel_gallons: Mapped[float | None] = mapped_column(Float, nullable=True)
    on_time_delivery_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_idle_hours: Mapped[float | None] = mapped_column(Float, nullable=True)


class TruckUtilizationMetric(TimestampMixin, Base):
    __tablename__ = "truck_utilization_metrics"

    truck_id: Mapped[str] = mapped_column(
        String, ForeignKey("trucks.truck_id"), primary_key=True
    )
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    trips_completed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_miles: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_mpg: Mapped[float | None] = mapped_column(Float, nullable=True)
    maintenance_events: Mapped[int | None] = mapped_column(Integer, nullable=True)
    maintenance_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    downtime_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    utilization_rate: Mapped[float | None] = mapped_column(Float, nullable=True)


class QuarantineRecord(Base):
    __tablename__ = "quarantine_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_table: Mapped[str] = mapped_column(String, nullable=False)
    error_message: Mapped[str] = mapped_column(String, nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

