import os
from getpass import getpass
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv

load_dotenv()


def get_snowflake_connection():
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


def main():
    with get_snowflake_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                CURRENT_USER(),
                CURRENT_ROLE(),
                CURRENT_WAREHOUSE(),
                CURRENT_DATABASE(),
                CURRENT_SCHEMA()
            """
        )

        result = cursor.fetchone()

        print("Snowflake connection successful!")
        print(result)


if __name__ == "__main__":
    main()