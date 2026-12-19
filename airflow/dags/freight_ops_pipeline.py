from datetime import datetime, timedelta

from airflow.decorators import dag
from airflow.operators.bash import BashOperator

INGEST_DIR = "/opt/airflow/project/ingestion"
SCRIPTS_DIR = "/opt/airflow/project/scripts"

default_args = {
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}


@dag(
    dag_id="freight_ops_postgres_to_snowflake",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["freight_ops", "postgres", "snowflake"],
)
def freight_ops_pipeline():
    ingest_postgres = BashOperator(
        task_id="ingest_postgres",
        bash_command=f'python {INGEST_DIR}/ingest.py --run-date "$RUN_DATE"',
        env={
            "RUN_DATE": "{{ ds }}",
            "PYTHONPATH": "/opt/airflow/project",
        },
    )

    load_snowflake = BashOperator(
        task_id="load_postgres_to_snowflake",
        bash_command=f'python {SCRIPTS_DIR}/load_postgres_to_snowflake.py --run-date "$RUN_DATE"',
        env={"RUN_DATE": "{{ ds }}"},
    )

    ingest_postgres >> load_snowflake


freight_ops_pipeline()
