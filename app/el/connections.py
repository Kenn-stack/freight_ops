"""Database connection factories."""

import os
from getpass import getpass
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()


def get_postgres_engine():
    """Create a PostgreSQL SQLAlchemy engine."""

    return create_engine(
        os.environ["DATABASE_URL"],
        pool_pre_ping=True,
    )


def get_snowflake_connection():
    """Create an authenticated Snowflake connection."""

    passphrase = os.getenv(
        "SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"
    )

    if passphrase is None:
        passphrase = getpass(
            "Enter Snowflake private key passphrase: "
        )

    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
        authenticator="SNOWFLAKE_JWT",
        private_key_file=str(
            Path(
                os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"]
            ).expanduser()
        ),
        private_key_password=passphrase,
        enable_server_session_keep_alive_auto_detection=False,
    )