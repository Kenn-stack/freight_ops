import os
from typing import Optional
from pydantic import BaseModel


class Settings(BaseModel):
    snowflake_account: str
    snowflake_user: str
    snowflake_role: Optional[str] = None
    snowflake_warehouse: str
    snowflake_database: str
    snowflake_schema: str
    snowflake_authenticator: str = "SNOWFLAKE_JWT"
    snowflake_private_key_path: Optional[str] = None
    snowflake_private_key_passphrase: Optional[str] = None
    snowflake_password: Optional[str] = None
    api_key: Optional[str] = None


def get_settings() -> Settings:
    return Settings(
        snowflake_account=os.getenv("SNOWFLAKE_API_ACCOUNT", ""),
        snowflake_user=os.getenv("SNOWFLAKE_API_USER", ""),
        snowflake_role=os.getenv("SNOWFLAKE_API_ROLE"),
        snowflake_warehouse=os.getenv("SNOWFLAKE_API_WAREHOUSE", ""),
        snowflake_database=os.getenv("SNOWFLAKE_API_DATABASE", ""),
        snowflake_schema=os.getenv("SNOWFLAKE_API_SCHEMA", ""),
        snowflake_authenticator=os.getenv("SNOWFLAKE_API_AUTHENTICATOR")
        or "SNOWFLAKE_JWT",
        snowflake_private_key_path=os.getenv("SNOWFLAKE_API_PRIVATE_KEY_PATH"),
        snowflake_private_key_passphrase=os.getenv(
            "SNOWFLAKE_API_PRIVATE_KEY_PASSPHRASE"
        ),
        snowflake_password=os.getenv("SNOWFLAKE_API_PASSWORD"),
        api_key=os.getenv("API_KEY"),
    )
