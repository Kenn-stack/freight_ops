
"""Load PostgreSQL business records into Snowflake."""

from uuid import uuid4

from snowflake.connector.pandas_tools import write_pandas
from sqlalchemy import types


def quote_identifier(name: str) -> str:
    """Safely quote a Snowflake identifier."""

    return '"' + name.replace('"', '""') + '"'


def map_data_type(column) -> str:
    """Map PostgreSQL column types to Snowflake types."""

    data_type = column.type

    if isinstance(data_type, types.Boolean):
        return "BOOLEAN"

    if isinstance(data_type, types.Integer):
        return "NUMBER(38, 0)"

    if isinstance(data_type, types.Float):
        return "FLOAT"

    if isinstance(data_type, types.Numeric):
        precision = data_type.precision or 38
        scale = data_type.scale or 0

        if precision > 38 or scale < 0 or scale > 37:
            raise ValueError(
                f"Unsupported numeric precision: {data_type}"
            )

        return f"NUMBER({precision}, {scale})"

    if isinstance(data_type, types.DateTime):
        if data_type.timezone:
            return "TIMESTAMP_TZ"

        return "TIMESTAMP_NTZ"

    if isinstance(data_type, types.Date):
        return "DATE"

    if isinstance(data_type, types.String):
        return "VARCHAR"

    raise TypeError(
        f"Unsupported PostgreSQL type: "
        f"{column.name} — {data_type}"
    )


def create_target_table(connection, source_table):
    """Create the permanent Snowflake RAW table."""

    table_name = quote_identifier(
        source_table.name.upper()
    )

    column_definitions = []

    for column in source_table.columns:
        column_name = quote_identifier(
            column.name.upper()
        )

        snowflake_type = map_data_type(column)

        nullable = "" if column.nullable else " NOT NULL"

        column_definitions.append(
            f"{column_name} {snowflake_type}{nullable}"
        )

    column_definitions.append(
        '"_LOADED_AT" TIMESTAMP_LTZ '
        'DEFAULT CURRENT_TIMESTAMP()'
    )

    columns_sql = ",\n".join(column_definitions)

    statement = f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            {columns_sql}
        )
    """

    with connection.cursor() as cursor:
        cursor.execute(statement)


def load_batch(
    connection,
    table_name: str,
    dataframe,
    primary_keys: list[str],
) -> int:
    """Bulk load and merge one DataFrame."""

    if dataframe.empty:
        return 0

    target = quote_identifier(table_name.upper())

    temp_name = (
        f"TMP_{table_name.upper()}_"
        f"{uuid4().hex[:12].upper()}"
    )

    temp_table = quote_identifier(temp_name)

    keys = [key.upper() for key in primary_keys]

    columns = list(dataframe.columns)

    business_columns = [
        column
        for column in columns
        if column not in keys
        and column != "CREATED_AT"
    ]

    join_condition = " AND ".join(
        f"t.{quote_identifier(key)} = "
        f"s.{quote_identifier(key)}"
        for key in keys
    )

    update_clause = ", ".join(
        f"t.{quote_identifier(column)} = "
        f"s.{quote_identifier(column)}"
        for column in business_columns
    )

    insert_columns = ", ".join(
        quote_identifier(column)
        for column in columns
    )

    insert_values = ", ".join(
        f"s.{quote_identifier(column)}"
        for column in columns
    )

    with connection.cursor() as cursor:
        cursor.execute(
            f"CREATE TEMPORARY TABLE "
            f"{temp_table} LIKE {target}"
        )

    try:
        success, _, loaded_rows, _ = write_pandas(
            conn=connection,
            df=dataframe,
            table_name=temp_name,
            auto_create_table=False,
            quote_identifiers=True,
            use_logical_type=True,
            on_error="ABORT_STATEMENT",
        )

        if not success or loaded_rows != len(dataframe):
            raise RuntimeError(
                f"Bulk load failed for {table_name}: "
                f"expected {len(dataframe)}, "
                f"loaded {loaded_rows}"
            )

        merge_statement = f"""
            MERGE INTO {target} AS t
            USING {temp_table} AS s
            ON {join_condition}

            WHEN MATCHED
                AND s."UPDATED_AT" > t."UPDATED_AT"
            THEN UPDATE SET
                {update_clause},
                t."_LOADED_AT" = CURRENT_TIMESTAMP()

            WHEN NOT MATCHED THEN INSERT (
                {insert_columns},
                "_LOADED_AT"
            )
            VALUES (
                {insert_values},
                CURRENT_TIMESTAMP()
            )
        """

        with connection.cursor() as cursor:
            cursor.execute(merge_statement)

        connection.commit()

        return loaded_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        with connection.cursor() as cursor:
            cursor.execute(
                f"DROP TABLE IF EXISTS {temp_table}"
            )


def get_target_count(connection, table_name: str) -> int:
    """Count records in a Snowflake RAW table."""

    target = quote_identifier(table_name.upper())

    with connection.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM {target}")

        return cursor.fetchone()[0]
