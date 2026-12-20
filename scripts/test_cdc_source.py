
"""Final integration checks for PostgreSQL CDC source readiness."""

import json
import os
from datetime import date
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import create_engine, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ingest import build_upsert_statement
from app.models import (
    Customer,
    DriverMonthlyMetric,
    QuarantineRecord,
)


load_dotenv()


def test_composite_key(session: Session) -> None:
    """Verify conditional upserts using a composite primary key."""

    table = DriverMonthlyMetric.__table__

    existing = session.execute(
        select(table).limit(1)
    ).mappings().one()

    record = dict(existing)

    original_updated_at = record.pop("updated_at")
    original_created_at = record.pop("created_at")

    conflict_cols = ["driver_id", "month"]

    def upsert():
        stmt = build_upsert_statement(
            model_cls=DriverMonthlyMetric,
            rows=[record],
            conflict_cols=conflict_cols,
        ).returning(
            table.c.driver_id,
            table.c.month,
        )

        return session.execute(stmt).all()

    # Identical composite-key record must be skipped.
    assert upsert() == []

    print("PASS: Identical composite-key record skipped")

    # Identify a numeric business column.
    numeric_columns = [
        column.name
        for column in table.columns
        if column.name not in {
            "driver_id",
            "month",
            "created_at",
            "updated_at",
        }
        and isinstance(record[column.name], (int, float))
        and not isinstance(record[column.name], bool)
    ]

    assert numeric_columns, "No numeric business column found"

    changed_column = numeric_columns[0]

    record[changed_column] += 1

    session.execute(text("SELECT pg_sleep(1)"))

    affected = upsert()

    assert len(affected) == 1

    updated = session.execute(
        select(table).where(
            table.c.driver_id == record["driver_id"],
            table.c.month == record["month"],
        )
    ).mappings().one()

    assert updated[changed_column] == record[changed_column]
    assert updated["created_at"] == original_created_at
    assert updated["updated_at"] > original_updated_at

    print("PASS: Changed composite-key record updated")


def test_savepoint(session: Session) -> None:
    """Verify recovery after a PostgreSQL integrity error."""

    table = Customer.__table__

    test_id = f"CDC_{uuid4().hex}"

    record = {
        "customer_id": test_id,
        "customer_name": "Savepoint Test Customer",
    }

    session.execute(insert(table).values(record))

    try:
        with session.begin_nested():
            # Deliberately insert a duplicate primary key.
            session.execute(insert(table).values(record))

    except IntegrityError:
        print("PASS: Integrity error caught using savepoint")

    else:
        raise AssertionError("Expected IntegrityError")

    # Confirm that the outer transaction still works.
    result = session.execute(
        select(table.c.customer_id).where(
            table.c.customer_id == test_id
        )
    ).scalar_one()

    assert result == test_id

    print("PASS: Transaction remains usable after error")


def test_quarantine(session: Session) -> None:
    """Verify JSON-compatible quarantine payloads."""

    raw_payload = {
        "customer_id": "CDC_QUARANTINE_TEST",
        "contract_start_date": date(2026, 12, 17),
        "credit_terms_days": None,
    }

    json_safe_payload = json.loads(
        json.dumps(raw_payload, default=str)
    )

    table = QuarantineRecord.__table__

    stmt = insert(table).values(
        source_table="customers",
        error_message="Controlled CDC integration test",
        raw_payload=json_safe_payload,
    ).returning(table.c.id)

    quarantine_id = session.execute(stmt).scalar_one()

    stored_payload = session.execute(
        select(table.c.raw_payload).where(
            table.c.id == quarantine_id
        )
    ).scalar_one()

    assert stored_payload["contract_start_date"] == "2026-12-17"
    assert stored_payload["credit_terms_days"] is None

    print("PASS: Quarantine JSONB serialization")


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"])

    try:
        with Session(engine) as session:
            try:
                test_composite_key(session)
                test_savepoint(session)
                test_quarantine(session)

            finally:
                session.rollback()
                print("All test data changes rolled back")

        print("\nAll final CDC source checks passed!")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
