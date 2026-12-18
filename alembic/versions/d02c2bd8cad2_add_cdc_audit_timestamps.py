"""add cdc audit timestamps

Revision ID: d02c2bd8cad2
Revises: 3c75559c2669
Create Date: 2026-12-17 16:55:00.610241

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = "d02c2bd8cad2"
down_revision: Union[str, Sequence[str], None] = "3c75559c2669"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Business tables participating in CDC.
CDC_TABLES = (
    "customers",
    "delivery_events",
    "driver_monthly_metrics",
    "drivers",
    "facilities",
    "fuel_purchases",
    "loads",
    "maintenance_records",
    "routes",
    "safety_incidents",
    "trailers",
    "trips",
    "truck_utilization_metrics",
    "trucks",
)


def upgrade() -> None:
    """Add CDC audit columns, indexes and triggers."""

    # 1. Add timestamp columns and indexes.
    for table_name in CDC_TABLES:
        op.add_column(
            table_name,
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            schema="public",
        )

        op.add_column(
            table_name,
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            schema="public",
        )

        op.create_index(
            op.f(f"ix_{table_name}_updated_at"),
            table_name,
            ["updated_at"],
            unique=False,
            schema="public",
        )

    # 2. Create the reusable timestamp trigger function.
    op.execute(
        """
        CREATE FUNCTION public.freight_set_audit_timestamps()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF TG_OP = 'INSERT' THEN
                NEW.created_at := clock_timestamp();
                NEW.updated_at := NEW.created_at;

                RETURN NEW;
            END IF;

            NEW.created_at := OLD.created_at;
            NEW.updated_at := OLD.updated_at;

            IF NEW IS DISTINCT FROM OLD THEN
                NEW.updated_at := clock_timestamp();
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )

    # 3. Attach the trigger to each business table.
    for table_name in CDC_TABLES:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table_name}_audit_timestamps
            BEFORE INSERT OR UPDATE
            ON public.{table_name}
            FOR EACH ROW
            EXECUTE FUNCTION public.freight_set_audit_timestamps();
            """
        )


def downgrade() -> None:
    """Remove CDC triggers, indexes and audit columns."""

    # 1. Remove table-level triggers.
    for table_name in reversed(CDC_TABLES):
        op.execute(
            f"""
            DROP TRIGGER trg_{table_name}_audit_timestamps
            ON public.{table_name};
            """
        )

    # 2. Remove the reusable trigger function.
    op.execute(
        """
        DROP FUNCTION public.freight_set_audit_timestamps();
        """
    )

    # 3. Remove indexes and timestamp columns.
    for table_name in reversed(CDC_TABLES):
        op.drop_index(
            op.f(f"ix_{table_name}_updated_at"),
            table_name=table_name,
            schema="public",
        )

        op.drop_column(
            table_name,
            "updated_at",
            schema="public",
        )

        op.drop_column(
            table_name,
            "created_at",
            schema="public",
        )