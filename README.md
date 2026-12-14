# Freight Ops Ingestion

Ingests the Kaggle Logistics Operations Database (2022–2024) CSV files into PostgreSQL 18 using SQLAlchemy and Alembic, enforces Pydantic data contracts, and saves malformed or orphan foreign-key rows to `quarantine_records`.

## Project Layout

freight_ops/
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── ingest.py
│   ├── models.py
│   └── schema.py
├── data/
│   └── *.csv
├── alembic.ini
├── docker-compose.yml
├── .env.example
└── .env

## Prerequisites

* Python environment managed with `uv`
* Docker and Docker Compose
* Dependencies installed in the project (`sqlalchemy`, `psycopg[binary]`, `alembic`, `pydantic`)

## 1. Environment and Alembic Setup

1. Create a `.env` file in the project root using .env-example:

2. In `alembic.ini`, leave `sqlalchemy.url` blank:

sqlalchemy.url =

3. In `alembic/env.py`, import `Base` from `app.models`, assign `target_metadata = Base.metadata`, and set `sqlalchemy.url` from `DATABASE_URL` via `os.getenv("DATABASE_URL")`:

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.models import Base

from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL environment variable is not set")

config.set_main_option("sqlalchemy.url", database_url)
target_metadata = Base.metadata

## 2. Start PostgreSQL 18

Start the database container:

docker compose up -d

Verify the container is running:

docker compose ps

## 3. Run Database Migrations

Generate the initial migration from `app.models` and apply it to PostgreSQL:

uv run alembic revision --autogenerate -m "initial migration"
uv run alembic upgrade head

## 4. Ingest CSV Data

Place the dataset CSV files inside `data/`, then run:

uv run python -m app.ingest

Valid rows are inserted into their target tables in `1,000`-row chunks, and rejected rows are recorded in `quarantine_records`.

