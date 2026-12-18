import os
from pydantic import BaseModel, Field


class Settings(BaseModel):
    snowflake_account: str = Field(min_length=1)
    snowflake_user: str = Field(min_length=1)
    snowflake_password: str | None = None
    snowflake_private_key_path: str | None = None
    snowflake_role: str | None = None
    snowflake_warehouse: str = Field(min_length=1)
    snowflake_database: str = Field(min_length=1)
    snowflake_schema: str = Field(min_length=1)
    api_key: str | None = None


def get_settings() -> Settings:
    return Settings(
        snowflake_account=os.getenv("SNOWFLAKE_ACCOUNT", ""),
        snowflake_user=os.getenv("SNOWFLAKE_USER", ""),
        snowflake_password=os.getenv("SNOWFLAKE_PASSWORD"),
        snowflake_private_key_path=os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH"),
        snowflake_role=os.getenv("SNOWFLAKE_ROLE"),
        snowflake_warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", ""),
        snowflake_database=os.getenv("SNOWFLAKE_DATABASE", ""),
        snowflake_schema=os.getenv("SNOWFLAKE_SCHEMA", ""),
        api_key=os.getenv("API_KEY"),
    )
