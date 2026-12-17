"""Extract validated business records from PostgreSQL."""

import pandas as pd
from sqlalchemy import MetaData, Table, select

from app.el.config import CHUNK_SIZE


def get_source_table(engine, table_name: str):
    """Reflect the PostgreSQL table structure."""

    return Table(
        table_name,
        MetaData(),
        schema="public",
        autoload_with=engine,
    )


def extract_table(
    engine,
    table,
    primary_keys: list[str],
    chunk_size: int = CHUNK_SIZE,
):
    """Extract PostgreSQL records in manageable chunks."""

    statement = select(table).order_by(
        *[table.c[key] for key in primary_keys]
    )

    with engine.connect() as connection:
        streaming_connection = connection.execution_options(
            stream_results=True
        )

        for dataframe in pd.read_sql(
            statement,
            streaming_connection,
            chunksize=chunk_size,
            dtype_backend="pyarrow",
        ):
            dataframe.columns = [
                column.upper()
                for column in dataframe.columns
            ]

            yield dataframe