import asyncio
from typing import Any
import snowflake.connector
from snowflake.connector import DictCursor

from .config import Settings


def _run_query_sync(
    settings: Settings,
    sql: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    connect_kwargs: dict[str, Any] = {
        "account": settings.snowflake_account,
        "user": settings.snowflake_user,
        "warehouse": settings.snowflake_warehouse,
        "database": settings.snowflake_database,
        "schema": settings.snowflake_schema,
    }
    if settings.snowflake_role:
        connect_kwargs["role"] = settings.snowflake_role
    if settings.snowflake_password:
        connect_kwargs["password"] = settings.snowflake_password

    with snowflake.connector.connect(**connect_kwargs) as conn:
        with conn.cursor(DictCursor) as cur:
            cur.execute(sql, params or {})
            return cur.fetchall()


async def execute_query(
    settings: Settings,
    sql: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    return await asyncio.to_thread(_run_query_sync, settings, sql, params)
