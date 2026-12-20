
"""Integration tests for PostgreSQL CDC upsert behaviour."""

import os
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.ingest import build_upsert_statement
from app.models import Customer


load_dotenv()


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"])

    test_id = f"CDC_{uuid4().hex}"

    customer = {
        "customer_id": test_id,
        "customer_name": "CDC Test Customer",
        "customer_type": "Retail",
        "credit_terms_days": 30,
        "primary_freight_type": None,
        "account_status": "Active",
        "contract_start_date": None,
        "annual_revenue_potential": None,
    }

    table = Customer.__table__

    def get_customer(session):
        return session.execute(
            select(table).where(
                table.c.customer_id == test_id
            )
        ).mappings().one()

    def upsert(session):
        stmt = build_upsert_statement(
            model_cls=Customer,
            rows=[customer],
            conflict_cols=["customer_id"],
        ).returning(table.c.customer_id)

        return session.execute(stmt).scalars().all()

    try:
        with Session(engine) as session:
            try:
                # Test 1: Insert a new customer.
                affected_ids = upsert(session)

                inserted = get_customer(session)

                original_created_at = inserted["created_at"]
                original_updated_at = inserted["updated_at"]

                assert affected_ids == [test_id]
                assert original_created_at is not None
                assert original_created_at == original_updated_at

                print("PASS: New record inserted")

                # Test 2: Update changed business data.
                session.execute(text("SELECT pg_sleep(1)"))

                customer["account_status"] = "Inactive"

                affected_ids = upsert(session)

                updated = get_customer(session)

                latest_updated_at = updated["updated_at"]

                assert affected_ids == [test_id]
                assert updated["account_status"] == "Inactive"
                assert updated["created_at"] == original_created_at
                assert latest_updated_at > original_updated_at

                print("PASS: Changed record updated")

                # Test 3: Repeat identical data.
                affected_ids = upsert(session)

                unchanged = get_customer(session)

                assert affected_ids == []
                assert unchanged["created_at"] == original_created_at
                assert unchanged["updated_at"] == latest_updated_at

                print("PASS: Identical record skipped")

                # Test 4: Change NULL to a non-NULL value.
                session.execute(text("SELECT pg_sleep(1)"))

                customer["primary_freight_type"] = "General"

                affected_ids = upsert(session)

                updated = get_customer(session)

                assert affected_ids == [test_id]
                assert updated["primary_freight_type"] == "General"
                assert updated["updated_at"] > latest_updated_at

                latest_updated_at = updated["updated_at"]

                print("PASS: NULL-to-value change detected")

                # Test 5: Change a non-NULL value to NULL.
                session.execute(text("SELECT pg_sleep(1)"))

                customer["primary_freight_type"] = None

                affected_ids = upsert(session)

                updated = get_customer(session)

                assert affected_ids == [test_id]
                assert updated["primary_freight_type"] is None
                assert updated["updated_at"] > latest_updated_at

                latest_updated_at = updated["updated_at"]

                print("PASS: Value-to-NULL change detected")

                # Test 6: Protect audit timestamps.
                session.execute(
                    text(
                        """
                        UPDATE customers
                        SET
                            created_at = '2000-01-01 00:00:00+00',
                            updated_at = '2000-01-01 00:00:00+00'
                        WHERE customer_id = :customer_id
                        """
                    ),
                    {"customer_id": test_id},
                )

                protected = get_customer(session)

                assert protected["created_at"] == original_created_at
                assert protected["updated_at"] == latest_updated_at

                print("PASS: Audit timestamps protected")

            finally:
                session.rollback()
                print("Test transaction rolled back")

        # Test 7: Verify rollback using a new session.
        with Session(engine) as session:
            remaining = session.execute(
                select(table.c.customer_id).where(
                    table.c.customer_id == test_id
                )
            ).scalar_one_or_none()

            assert remaining is None

            print("PASS: Test record removed")

        print("\nAll CDC upsert tests passed!")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
