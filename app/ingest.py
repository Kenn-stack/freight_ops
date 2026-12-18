import csv
import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError
from sqlalchemy import create_engine, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from logger.logging import logger

from .models import (
    Customer,
    DeliveryEvent,
    Driver,
    DriverMonthlyMetric,
    Facility,
    FuelPurchase,
    Load,
    MaintenanceRecord,
    QuarantineRecord,
    Route,
    SafetyIncident,
    Trailer,
    Trip,
    Truck,
    TruckUtilizationMetric,
)
from .schema import (
    CustomerSchema,
    DeliveryEventSchema,
    DriverMonthlyMetricSchema,
    DriverSchema,
    FacilitySchema,
    FuelPurchaseSchema,
    LoadSchema,
    MaintenanceRecordSchema,
    RouteSchema,
    SafetyIncidentSchema,
    TrailerSchema,
    TripSchema,
    TruckSchema,
    TruckUtilizationMetricSchema,
)

load_dotenv()  # Load environment variables from .env file

DATABASE_URL = os.getenv("DATABASE_URL")

CHUNK_SIZE = 1000


def empty_strings_to_none(row: dict[str, str]) -> dict[str, Any]:
    return {k: (None if v == "" else v) for k, v in row.items()}


def chunked(items: list[dict[str, Any]], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def get_valid_parent_ids(session: Session, model_cls, col_name: str) -> set[Any]:
    col = getattr(model_cls, col_name)
    return {val for (val,) in session.execute(select(col)).all() if val is not None}


def filter_orphan_fks(
    rows: list[dict[str, Any]],
    fk_checks: list[tuple[str, set[Any]]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not fk_checks:
        return rows, []

    kept: list[dict[str, Any]] = []
    orphans: list[dict[str, Any]] = []

    for row in rows:
        missing = [
            f"{col}='{row[col]}'"
            for col, valid_ids in fk_checks
            if row.get(col) is not None and row[col] not in valid_ids
        ]
        if missing:
            orphans.append(
                {
                    "reason": f"Missing foreign key reference: {', '.join(missing)}",
                    "row": row,
                }
            )
        else:
            kept.append(row)

    return kept, orphans


def build_upsert_statement(
    model_cls,
    rows: list[dict[str, Any]],
    conflict_cols: list[str],
):
    """Build a conditional PostgreSQL upsert statement."""

    table = model_cls.__table__

    stmt = insert(table).values(rows)

    excluded_columns = {
        *conflict_cols,
        "created_at",
        "updated_at",
    }

    update_columns = [
        column.name
        for column in table.columns
        if column.name not in excluded_columns
    ]

    if not update_columns:
        return stmt.on_conflict_do_nothing(
            index_elements=conflict_cols
        )

    update_values = {
        column_name: stmt.excluded[column_name]
        for column_name in update_columns
    }

    change_conditions = [
        table.c[column_name].is_distinct_from(
            stmt.excluded[column_name]
        )
        for column_name in update_columns
    ]

    return stmt.on_conflict_do_update(
        index_elements=conflict_cols,
        set_=update_values,
        where=or_(*change_conditions),
    )


def ingest_csv(
    engine,
    csv_path: Path,
    model_cls,
    schema_cls: type[BaseModel],
    conflict_cols: list[str],
    fk_specs: list[tuple[str, Any, str]] | None = None,
) -> None:
    valid_rows: list[dict[str, Any]] = []
    quarantined_rows: list[dict[str, Any]] = []
    seen_keys: set[tuple[Any, ...]] = set()

    with csv_path.open(mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for raw_row in reader:
            cleaned_input = empty_strings_to_none(raw_row)
            try:
                validated = schema_cls.model_validate(cleaned_input)
                row_data = validated.model_dump()
            except ValidationError as exc:
                quarantined_rows.append(
                    {
                        "source_table": model_cls.__tablename__,
                        "error_message": str(exc),
                        "raw_payload": dict(raw_row),
                    }
                )
                continue

            # Deduplicate primary/conflict keys within the same CSV batch
            key_tuple = tuple(row_data[col] for col in conflict_cols)
            if key_tuple in seen_keys:
                quarantined_rows.append(
                    {
                        "source_table": model_cls.__tablename__,
                        "error_message": f"Duplicate key in batch: {key_tuple}",
                        "raw_payload": dict(raw_row),
                    }
                )
                continue
            seen_keys.add(key_tuple)
            valid_rows.append(row_data)

    with Session(engine) as session:
        # Check foreign keys against existing parent rows in Postgres
        fk_checks: list[tuple[str, set[Any]]] = []
        if fk_specs:
            for fk_col, parent_model, parent_col in fk_specs:
                fk_checks.append(
                    (fk_col, get_valid_parent_ids(session, parent_model, parent_col))
                )

        insertable_rows, orphan_items = filter_orphan_fks(valid_rows, fk_checks)
        for item in orphan_items:
            quarantined_rows.append(
                {
                    "source_table": model_cls.__tablename__,
                    "error_message": item["reason"],
                    "raw_payload": item["row"],
                }
            )

        # Upsert valid rows in chunks.
        for batch in chunked(
            insertable_rows,
            CHUNK_SIZE,
        ):
            try:
                with session.begin_nested():
                    stmt = build_upsert_statement(
                        model_cls=model_cls,
                        rows=batch,
                        conflict_cols=conflict_cols,
                    )

                    session.execute(stmt)

            except IntegrityError:
                # Retry individual records when a batch fails.
                for single_row in batch:
                    try:
                        with session.begin_nested():
                            stmt = build_upsert_statement(
                                model_cls=model_cls,
                                rows=[single_row],
                                conflict_cols=conflict_cols,
                            )

                            session.execute(stmt)

                    except IntegrityError as row_exc:
                        quarantined_rows.append(
                            {
                                "source_table": (
                                    model_cls.__tablename__
                                ),
                                "error_message": str(row_exc),
                                "raw_payload": single_row,
                            }
                        )

        # Insert quarantined rows in chunks.
        for q_batch in chunked(quarantined_rows, CHUNK_SIZE):
            json_safe_batch = [
                {
                    **record,
                    "raw_payload": json.loads(
                        json.dumps(
                            record["raw_payload"],
                            default=str,
                        )
                    ),
                }
                for record in q_batch
    ]

    session.execute(
        insert(QuarantineRecord).values(json_safe_batch)
    )

    logger.info(
        f"{model_cls.__tablename__}: {len(insertable_rows)} inserted/processed, "
        f"{len(quarantined_rows)} quarantined"
    )


def main() -> None:
    data_dir = Path("data")
    engine = create_engine(DATABASE_URL)

    # Tuple format: (filename, Model, Schema, conflict_cols, fk_specs)
    # fk_specs format: (child_fk_col, ParentModel, parent_pk_col)
    pipeline = [
        ("customers.csv", Customer, CustomerSchema, ["customer_id"], None),
        ("drivers.csv", Driver, DriverSchema, ["driver_id"], None),
        ("facilities.csv", Facility, FacilitySchema, ["facility_id"], None),
        ("routes.csv", Route, RouteSchema, ["route_id"], None),
        ("trailers.csv", Trailer, TrailerSchema, ["trailer_id"], None),
        ("trucks.csv", Truck, TruckSchema, ["truck_id"], None),
        (
            "loads.csv",
            Load,
            LoadSchema,
            ["load_id"],
            [
                ("customer_id", Customer, "customer_id"),
                ("route_id", Route, "route_id"),
            ],
        ),
        (
            "trips.csv",
            Trip,
            TripSchema,
            ["trip_id"],
            [
                ("load_id", Load, "load_id"),
                ("driver_id", Driver, "driver_id"),
                ("truck_id", Truck, "truck_id"),
                ("trailer_id", Trailer, "trailer_id"),
            ],
        ),
        (
            "delivery_events.csv",
            DeliveryEvent,
            DeliveryEventSchema,
            ["event_id"],
            [
                ("load_id", Load, "load_id"),
                ("trip_id", Trip, "trip_id"),
                ("facility_id", Facility, "facility_id"),
            ],
        ),
        (
            "fuel_purchases.csv",
            FuelPurchase,
            FuelPurchaseSchema,
            ["fuel_purchase_id"],
            [
                ("trip_id", Trip, "trip_id"),
                ("truck_id", Truck, "truck_id"),
                ("driver_id", Driver, "driver_id"),
            ],
        ),
        (
            "maintenance_records.csv",
            MaintenanceRecord,
            MaintenanceRecordSchema,
            ["maintenance_id"],
            [("truck_id", Truck, "truck_id")],
        ),
        (
            "safety_incidents.csv",
            SafetyIncident,
            SafetyIncidentSchema,
            ["incident_id"],
            [
                ("trip_id", Trip, "trip_id"),
                ("truck_id", Truck, "truck_id"),
                ("driver_id", Driver, "driver_id"),
            ],
        ),
        (
            "driver_monthly_metrics.csv",
            DriverMonthlyMetric,
            DriverMonthlyMetricSchema,
            ["driver_id", "month"],
            [("driver_id", Driver, "driver_id")],
        ),
        (
            "truck_utilization_metrics.csv",
            TruckUtilizationMetric,
            TruckUtilizationMetricSchema,
            ["truck_id", "month"],
            [("truck_id", Truck, "truck_id")],
        ),
    ]

    for filename, model_cls, schema_cls, conflict_cols, fk_specs in pipeline:
        csv_file = data_dir / filename
        if csv_file.exists():
            ingest_csv(engine, csv_file, model_cls, schema_cls, conflict_cols, fk_specs)


if __name__ == "__main__":
    main()
