from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI, HTTPException, Query
import snowflake.connector

from .config import get_settings

app = FastAPI(title="Logistics Analytics API")

SQL_DIR = Path(__file__).resolve().parent / "sql"


@lru_cache(maxsize=None)
def load_sql(filename: str) -> str:
    return (SQL_DIR / filename).read_text(encoding="utf-8")


@lru_cache(maxsize=4)
def load_private_key_der(key_path: str, passphrase: str | None = None) -> bytes:
    pem_bytes = Path(key_path).read_bytes()
    pwd = passphrase.encode("utf-8") if passphrase else None
    key = serialization.load_pem_private_key(pem_bytes, password=pwd)
    return key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


def build_snowflake_connect_kwargs(settings: Any) -> dict[str, Any]:
    connect_kwargs: dict[str, Any] = {
        "account": settings.snowflake_account,
        "user": settings.snowflake_user,
        "role": settings.snowflake_role,
        "warehouse": settings.snowflake_warehouse,
        "database": settings.snowflake_database,
        "schema": settings.snowflake_schema,
    }

    private_key_path = getattr(settings, "snowflake_private_key_path", None)
    if private_key_path:
        authenticator = (
            getattr(settings, "snowflake_authenticator", None) or "SNOWFLAKE_JWT"
        )
        passphrase = getattr(settings, "snowflake_private_key_passphrase", None)
        connect_kwargs["authenticator"] = authenticator
        connect_kwargs["private_key"] = load_private_key_der(
            private_key_path,
            passphrase=passphrase,
        )
        return connect_kwargs

    password = getattr(settings, "snowflake_password", None)
    if not password:
        raise RuntimeError(
            "Snowflake authentication misconfigured: set "
            "SNOWFLAKE_API_PRIVATE_KEY_PATH for key-pair JWT auth or "
            "SNOWFLAKE_PASSWORD for password auth."
        )
    connect_kwargs["password"] = password
    return connect_kwargs


def run_query(filename: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    settings = get_settings()
    conn = None
    try:
        connect_kwargs = build_snowflake_connect_kwargs(settings)
        conn = snowflake.connector.connect(**connect_kwargs)
        with conn.cursor(snowflake.connector.DictCursor) as cur:
            cur.execute(load_sql(filename), params)
            return cur.fetchall()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        if conn is not None:
            conn.close()


@app.get(
    "/analytics/driver-net-fuel-margin",
    summary="Driver Net Fuel Margin",
    description=(
        "Compares how much revenue each driver brings in against their actual fuel purchases, "
        "returning revenue after fuel, fuel as a percentage of revenue, and net revenue per mile."
    ),
)
def get_driver_net_fuel_margin(
    start_date: date = Query(
        default=date(2024, 1, 1), description="Start date (YYYY-MM-DD)"
    ),
    end_date: date = Query(
        default=date(2024, 12, 31), description="End date (YYYY-MM-DD)"
    ),
    home_terminal: Optional[str] = Query(
        default=None, description="Optional home terminal filter (e.g., Denver)"
    ),
    limit: int = Query(
        default=20, ge=1, le=100, description="Maximum number of drivers to return"
    ),
):
    rows = run_query(
        "driver_net_fuel_margin.sql",
        {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "start_month": start_date.replace(day=1).isoformat(),
            "end_month": end_date.replace(day=1).isoformat(),
            "home_terminal": home_terminal,
            "limit": limit,
        },
    )
    return {"count": len(rows), "data": rows}


@app.get(
    "/analytics/customer-revenue-delivery-friction",
    summary="Customer Revenue & Delivery Friction",
    description=(
        "Shows total gross revenue each customer generates (including surcharges and accessorials) "
        "alongside average truck detention minutes and on-time delivery percentage."
    ),
)
def get_customer_revenue_delivery_friction(
    start_date: date = Query(
        default=date(2024, 1, 1), description="Start date (YYYY-MM-DD)"
    ),
    end_date: date = Query(
        default=date(2024, 12, 31), description="End date (YYYY-MM-DD)"
    ),
    customer_type: Optional[str] = Query(
        default=None, description="Optional customer type filter (e.g., Dedicated)"
    ),
    limit: int = Query(
        default=20, ge=1, le=100, description="Maximum number of customers to return"
    ),
):
    rows = run_query(
        "customer_revenue_delivery_friction.sql",
        {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "customer_type": customer_type,
            "limit": limit,
        },
    )
    return {"count": len(rows), "data": rows}


@app.get(
    "/analytics/truck-maintenance-to-revenue",
    summary="Fleet Maintenance-to-Revenue Ratio",
    description=(
        "Measures how much maintenance costs and downtime eat into each truck's revenue "
        "and average utilization over the selected date range."
    ),
)
def get_truck_maintenance_to_revenue(
    start_date: date = Query(
        default=date(2024, 1, 1), description="Start date (YYYY-MM-DD)"
    ),
    end_date: date = Query(
        default=date(2024, 12, 31), description="End date (YYYY-MM-DD)"
    ),
    home_terminal: Optional[str] = Query(
        default=None, description="Optional home terminal filter (e.g., Omaha)"
    ),
    limit: int = Query(
        default=20, ge=1, le=100, description="Maximum number of trucks to return"
    ),
):
    rows = run_query(
        "truck_maintenance_to_revenue.sql",
        {
            "start_month": start_date.replace(day=1).isoformat(),
            "end_month": end_date.replace(day=1).isoformat(),
            "home_terminal": home_terminal,
            "limit": limit,
        },
    )
    return {"count": len(rows), "data": rows}
