
"""Execute the initial PostgreSQL-to-Snowflake load."""

import argparse
import logging

from sqlalchemy import func, select

from app.el.config import TABLE_PRIMARY_KEYS
from app.el.connections import (
    get_postgres_engine,
    get_snowflake_connection,
)
from app.el.extractor import (
    extract_table,
    get_source_table,
)
from app.el.loader import (
    create_target_table,
    get_target_count,
    load_batch,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Load PostgreSQL tables into Snowflake"
    )

    parser.add_argument(
        "--table",
        choices=list(TABLE_PRIMARY_KEYS),
        help="Load one table instead of all tables",
    )

    args = parser.parse_args()

    tables = (
        [args.table]
        if args.table
        else list(TABLE_PRIMARY_KEYS)
    )

    engine = get_postgres_engine()

    try:
        with get_snowflake_connection() as snowflake:

            with snowflake.cursor() as cursor:
                cursor.execute(
                    "USE DATABASE FREIGHT_DB"
                )
                cursor.execute("USE SCHEMA RAW")

            total_rows = 0

            for table_name in tables:

                logger.info(
                    "Processing table: %s",
                    table_name,
                )

                primary_keys = TABLE_PRIMARY_KEYS[
                    table_name
                ]

                source_table = get_source_table(
                    engine,
                    table_name,
                )

                create_target_table(
                    snowflake,
                    source_table,
                )

                extracted_rows = 0

                for dataframe in extract_table(
                    engine,
                    source_table,
                    primary_keys,
                ):
                    loaded = load_batch(
                        connection=snowflake,
                        table_name=table_name,
                        dataframe=dataframe,
                        primary_keys=primary_keys,
                    )

                    extracted_rows += loaded

                    logger.info(
                        "%s | Batch loaded: %s",
                        table_name,
                        loaded,
                    )

                with engine.connect() as postgres:
                    source_count = postgres.execute(
                        select(func.count()).select_from(
                            source_table
                        )
                    ).scalar_one()

                target_count = get_target_count(
                    snowflake,
                    table_name,
                )

                logger.info(
                    "%s | Source: %s | Target: %s",
                    table_name,
                    source_count,
                    target_count,
                )

                if source_count != target_count:
                    raise RuntimeError(
                        f"Row count mismatch: {table_name}"
                    )

                total_rows += extracted_rows

                logger.info(
                    "SUCCESS: %s",
                    table_name,
                )

            logger.info(
                "Initial load completed: "
                "%s tables, %s rows processed",
                len(tables),
                total_rows,
            )

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
