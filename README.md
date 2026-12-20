# Freight Ops: Logistics Data Platform

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-Data_Warehouse-29B5E8?logo=snowflake&logoColor=white)
![dbt Core](https://img.shields.io/badge/dbt_Core-1.12.8-FF694B?logo=dbt&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-2.10.4-017CEE?logo=apacheairflow&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Docker-009688?logo=fastapi&logoColor=white)
![dbt build](https://img.shields.io/badge/dbt_build-44%2F44_passing-2EA44F)

An end-to-end data platform for a US trucking and freight operator. It ingests raw operational exports, enforces data contracts and quarantines bad records, tracks changes with CDC, loads a cloud warehouse, transforms data into a Kimball-style dimensional model with dbt, orchestrates the workflow with Airflow, and serves curated analytics and LLM-powered tool calling through a containerised FastAPI service.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture](#2-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Dataset and Scope](#4-dataset-and-scope)
5. [Repository Structure](#5-repository-structure)
6. [Getting Started](#6-getting-started)
7. [Operational Database (PostgreSQL)](#7-operational-database-postgresql)
8. [Ingestion and Data Quality](#8-ingestion-and-data-quality)
9. [Warehouse Loading (PostgreSQL to Snowflake)](#9-warehouse-loading-postgresql-to-snowflake)
10. [Transformation and Dimensional Model (dbt)](#10-transformation-and-dimensional-model-dbt)
11. [Orchestration (Airflow)](#11-orchestration-airflow)
12. [Analytics API and LLM Workflow (FastAPI)](#12-analytics-api-and-llm-workflow-fastapi)
13. [Security and Access Management](#13-security-and-access-management)
14. [Testing and Validation](#14-testing-and-validation)
15. [Data Dictionary](#15-data-dictionary)
16. [Design Decisions](#16-design-decisions)
17. [Example Inputs and Outputs](#17-example-inputs-and-outputs)
18. [Known Limitations and Roadmap](#18-known-limitations-and-roadmap)
19. [Troubleshooting](#19-troubleshooting)
20. [Contributors](#20-contributors)

---

## 1. Project Overview

The business generates multi-table operational records across fleet assets, shipments, deliveries, fuel spend and maintenance. This platform turns those raw exports into a reliable, production-style system that:

- Stores transactional data in a normalised relational database with enforced constraints.
- Ingests data in batches with strict Pydantic data contracts and quarantines malformed records instead of failing the run.
- Detects new and changed records through audit timestamps, database triggers and conditional upserts (timestamp-based CDC).
- Loads validated data into Snowflake idempotently using `MERGE`, so reruns never create duplicates.
- Transforms raw data into tested staging, intermediate and mart layers using dbt.
- Exposes curated analytics and governed LLM tool calling through a containerised REST API.
- Uses least-privilege, key-pair-authenticated service identities throughout.

## 2. Architecture

### 2.1 System architecture

```mermaid
flowchart LR
    subgraph SRC["Source"]
        CSV["Operational CSV exports<br/>(Kaggle logistics dataset)"]
    end

    subgraph LOCAL["Containerised local stack (Docker Compose)"]
        ING["Ingestion service<br/>Pydantic contracts, FK checks,<br/>conditional upserts"]
        PG[("PostgreSQL 18<br/>freight DB<br/>14 business tables +<br/>quarantine_records")]
        AF["Apache Airflow 2.10.4"]
        API["FastAPI service<br/>(separate container)"]
    end

    subgraph SF["Snowflake FREIGHT_DB (AWS, Cape Town)"]
        RAW["RAW<br/>14 tables"]
        STG["STAGING<br/>14 views"]
        INT["INTERMEDIATE<br/>2 views"]
        MRT["MARTS<br/>6 dims + 8 facts"]
        CTL["CONTROL<br/>pipeline metadata"]
    end

    LLM["Groq LLM<br/>tool calling"]
    BI["BI / Analytics consumers"]

    CSV --> ING --> PG
    PG -- "Python EL<br/>(batched, MERGE)" --> RAW
    RAW -- "dbt" --> STG --> INT --> MRT
    MRT --> API
    RAW --> API
    API <--> LLM
    MRT --> BI
    AF -. "orchestrates" .-> ING
    AF -. "orchestrates" .-> RAW
    AF -. "orchestrates" .-> MRT
    PG -. "shares instance<br/>(Airflow metadata)" .- AF
```

### 2.2 Data flow

The platform follows an ELT pattern.

| Stage | What happens |
|---|---|
| 1. Ingest | CSVs are validated with Pydantic, checked for foreign-key integrity and upserted into PostgreSQL. Rejected rows go to `quarantine_records`. |
| 2. Track changes | Database triggers maintain `created_at` and `updated_at`, so downstream extraction can identify changed rows. |
| 3. Extract and load | A Python EL package reads PostgreSQL in batches of up to 50,000 rows and merges them into Snowflake `RAW`. |
| 4. Transform | dbt builds `STAGING`, `INTERMEDIATE` and `MARTS` and runs data tests. |
| 5. Serve | FastAPI reads curated data from Snowflake and exposes analytics and LLM tool-calling endpoints. |

Snowflake's connector stages data internally as temporary Parquet files, so no external S3 bucket is required for the warehouse load. This keeps infrastructure simple for the scope of this project.

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Language and packaging | Python 3.13, `uv` |
| Operational database | PostgreSQL 18 (Docker container `freight_postgres`) |
| ORM and migrations | SQLAlchemy 2.0, Alembic |
| Data validation | Pydantic |
| Extraction and processing | Pandas, PyArrow |
| Data warehouse | Snowflake (database `FREIGHT_DB`, warehouse `FREIGHT_WH`) |
| Warehouse connectivity | Snowflake Python Connector (`write_pandas`), dbt-snowflake 1.12.6 |
| Analytics engineering | dbt Core 1.12.8 |
| Orchestration | Apache Airflow 2.10.4 |
| API | FastAPI, Docker (`docker-compose.api.yml`) |
| LLM | Groq (tool calling) |
| Authentication | RSA key-pair (JWT) for all Snowflake service users |
| Version control | Git and GitHub |

## 4. Dataset and Scope

**Source:** [Logistics Operations Database (2022 to 2024)](https://www.kaggle.com/datasets/yogape/logistics-operations-database) on Kaggle.

The platform uses all 14 tables of the dataset. The dataset contains intentional data-quality issues, including an approximate 2% null rate in driver and truck assignments, which the ingestion layer is designed to handle.

| Table | Rows loaded |
|---|---:|
| customers | 200 |
| drivers | 150 |
| facilities | 50 |
| routes | 58 |
| trailers | 180 |
| trucks | 120 |
| loads | 85,410 |
| trips | 85,410 |
| delivery_events | 170,820 |
| fuel_purchases | 196,442 |
| maintenance_records | 2,920 |
| safety_incidents | 170 |
| driver_monthly_metrics | 4,464 |
| truck_utilization_metrics | 3,312 |
| **Total** | **549,706** |

## 5. Repository Structure

> Folder names below reflect the current repository layout. If you reorganise modules, update this section.

```text
freight_ops/
├── airflow/
├── alembic/
│   ├── versions/
│   │   ├── 3c75559c2669_changed_schema_properties_for_.py
│   │   └── 545f7a76874f_initial_migration.py
│   ├── README
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── ingest.py
│   ├── models.py
│   └── schema.py
├── dbt/
│   ├── analyses/
│   ├── macros/
│   │   └── generate_schema_name.sql
│   ├── models/
│   │   ├── staging/
│   │   │   ├── sources.yml
│   │   │   ├── stg_customers.sql
│   │   │   ├── stg_delivery_events.sql
│   │   │   ├── stg_driver_monthly_metrics.sql
│   │   │   ├── stg_drivers.sql
│   │   │   ├── stg_facilities.sql
│   │   │   ├── stg_fuel_purchases.sql
│   │   │   ├── stg_loads.sql
│   │   │   ├── stg_maintenance_records.sql
│   │   │   ├── stg_routes.sql
│   │   │   ├── stg_safety_incidents.sql
│   │   │   ├── stg_trailers.sql
│   │   │   ├── stg_trips.sql
│   │   │   ├── stg_truck_utilization_metrics.sql
│   │   │   └── stg_trucks.sql
│   │   ├── intermediate/
│   │   │   ├── int_delivery_milestones.sql
│   │   │   └── int_load_trips.sql
│   │   └── marts/
│   │       ├── dim_customers.sql
│   │       ├── dim_drivers.sql
│   │       ├── dim_facilities.sql
│   │       ├── dim_routes.sql
│   │       ├── dim_trailers.sql
│   │       ├── dim_trucks.sql
│   │       ├── fct_delivery_events.sql
│   │       ├── fct_driver_monthly_metrics.sql
│   │       ├── fct_fuel_purchases.sql
│   │       ├── fct_loads.sql
│   │       ├── fct_maintenance_records.sql
│   │       ├── fct_safety_incidents.sql
│   │       ├── fct_trips.sql
│   │       ├── fct_truck_utilization_metrics.sql
│   │       └── schema.yml
│   ├── seeds/
│   ├── snapshots/
│   │   └── snapshots.yml
│   ├── tests/
│   ├── README.md
│   └── dbt_project.yml
├── docs/
├── infra/
├── logger/
│   └── logging.py
├── scripts/
├── sql/
├── tests/
├── .env-example
├── .python-version
├── README.md
├── alembic.ini
├── docker-compose.yml
├── main.py
├── pyproject.toml
└── uv.lock
```

## 6. Getting Started

### 6.1 Prerequisites

- Git
- Docker and Docker Compose
- Python 3.13 and [`uv`](https://docs.astral.sh/uv/)
- Access to the Snowflake account (`FREIGHT_DB`)
- An RSA key pair registered against each Snowflake service user you will use
- A Groq API key (only required for the LLM endpoints)

### 6.2 Clone and install

```bash
git clone https://github.com/Kenn-stack/freight_ops.git
cd freight_ops
uv sync --locked
```

### 6.3 Environment variables

Create a local `.env` file. **Never commit this file or any private key.**

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL SQLAlchemy URL, e.g. `postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/freight` |
| `SNOWFLAKE_ACCOUNT` | Snowflake account identifier |
| `SNOWFLAKE_USER` | Service user (e.g. `FREIGHT_EL_USER`) |
| `SNOWFLAKE_ROLE` | Role for that user (e.g. `FREIGHT_PIPELINE_ROLE`) |
| `SNOWFLAKE_WAREHOUSE` | `FREIGHT_WH` |
| `SNOWFLAKE_DATABASE` | `FREIGHT_DB` |
| `SNOWFLAKE_SCHEMA` | `RAW` for the EL process |
| `SNOWFLAKE_AUTHENTICATOR` | `SNOWFLAKE_JWT` |
| `SNOWFLAKE_PRIVATE_KEY_PATH` | Absolute path to the `.p8` private key, stored outside the repo |
| `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE` | Key passphrase, injected at runtime (if the key is encrypted) |
| `GROQ_API_KEY` | Groq credential for LLM tool calling |

```env
DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@127.0.0.1:5432/freight

SNOWFLAKE_ACCOUNT=YOUR_ACCOUNT_IDENTIFIER
SNOWFLAKE_USER=FREIGHT_EL_USER
SNOWFLAKE_ROLE=FREIGHT_PIPELINE_ROLE
SNOWFLAKE_WAREHOUSE=FREIGHT_WH
SNOWFLAKE_DATABASE=FREIGHT_DB
SNOWFLAKE_SCHEMA=RAW
SNOWFLAKE_AUTHENTICATOR=SNOWFLAKE_JWT
SNOWFLAKE_PRIVATE_KEY_PATH=/secure/path/to/private_key.p8
```

dbt reads its own connection profile from outside the repository at `$HOME/.dbt-freight_ops/profiles.yml`.

### 6.4 Start the stack

```bash
# PostgreSQL (and Airflow, per compose configuration)
docker compose up -d postgres

# FastAPI service (separate container)
docker compose -f docker-compose.api.yml up -d --build
```

### 6.5 Apply migrations

```bash
uv run --locked alembic upgrade head
```

### 6.6 Ingest data into PostgreSQL

Run the ingestion module so the 14 business tables are populated before loading Snowflake. Invalid rows are written to `quarantine_records`.

### 6.7 Verify Snowflake connectivity

```bash
uv run --locked python -m scripts.test_snowflake_connection
```

A successful run returns the authenticated user, role, warehouse, database and schema.

### 6.8 Load PostgreSQL into Snowflake

```bash
# Smoke test with one table
uv run --locked python -m scripts.initial_load --table customers

# Full load of all 14 tables, with row-count reconciliation
uv run --locked python -m scripts.initial_load
```

### 6.9 Build the dbt models

```powershell
uv run dbt debug --project-dir . --profiles-dir "$HOME\.dbt-freight_ops"
uv run dbt build --project-dir . --profiles-dir "$HOME\.dbt-freight_ops"
```

Run these from the `dbt_freight_ops/` directory. On macOS or Linux, replace `$HOME\.dbt-freight_ops` with `$HOME/.dbt-freight_ops`.

### 6.10 Explore the API

Once the API container is running, FastAPI's interactive documentation is available at `/docs` on the service's host and port.

## 7. Operational Database (PostgreSQL)

PostgreSQL 18 is the operational (OLTP) source of truth for the platform and runs in the `freight_postgres` container.

### 7.1 Operational ERD

Relationships are shown at the entity level. Column-level definitions live in `app/models.py` and the Alembic migrations.

```mermaid
erDiagram
    CUSTOMERS ||--o{ LOADS : places
    ROUTES ||--o{ LOADS : "travelled by"
    LOADS ||--o{ TRIPS : "moved in"
    DRIVERS ||--o{ TRIPS : drives
    TRUCKS ||--o{ TRIPS : "hauls with"
    TRAILERS ||--o{ TRIPS : "tows"
    TRIPS ||--o{ DELIVERY_EVENTS : generates
    FACILITIES ||--o{ DELIVERY_EVENTS : "occurs at"
    TRIPS ||--o{ FUEL_PURCHASES : incurs
    TRUCKS ||--o{ MAINTENANCE_RECORDS : "serviced in"
    TRIPS ||--o{ SAFETY_INCIDENTS : "may involve"
    DRIVERS ||--o{ DRIVER_MONTHLY_METRICS : "summarised by"
    TRUCKS ||--o{ TRUCK_UTILIZATION_METRICS : "summarised by"
```

The schema is a normalised parent-child design across 14 domain tables, plus a dedicated `quarantine_records` table for rejected payloads.

### 7.2 Schema and migration governance

- **SQLAlchemy 2.0 ORM models** define the schema; **Alembic** versions every change.
- Apache Airflow's metadata tables share the `public` schema of the `freight` database. To keep Alembic from touching or dropping them, `--autogenerate` is scoped with an `include_object` whitelist built from `target_metadata.tables`.

### 7.3 Change data capture preparation

The original tables had no change-tracking columns. Two timezone-aware audit columns were added to all 14 business tables through a reusable mixin:

```python
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True,
    )
```

- An index on `updated_at` supports efficient timestamp-based incremental extraction.
- The change was applied with the Alembic migration `d02c2bd8cad2_add_cdc_audit_timestamps.py`, after a database backup.
- Existing rows received an initial audit baseline at migration time. These timestamps do **not** represent the original business event dates.

### 7.4 Automatic timestamp management (triggers)

Database triggers manage the audit columns so behaviour is consistent regardless of which application writes the data.

| Operation | `created_at` | `updated_at` |
|---|---|---|
| Insert new record | Set | Set |
| Update with changed values | Unchanged | New timestamp |
| Update with identical values | Unchanged | Unchanged |

## 8. Ingestion and Data Quality

### 8.1 Pipeline

```mermaid
flowchart TD
    A["Read CSV<br/>(topological parent-to-child order)"] --> B["Normalise empty strings to None"]
    B --> C{"Pydantic<br/>schema valid?"}
    C -- No --> Q[("quarantine_records")]
    C -- Yes --> D{"Foreign keys exist<br/>in live Postgres parents?"}
    D -- No --> Q
    D -- Yes --> E{"Duplicate conflict key<br/>within batch?"}
    E -- Yes --> Q
    E -- No --> F["Conditional upsert<br/>INSERT ... ON CONFLICT DO UPDATE<br/>WHERE values IS DISTINCT FROM"]
    F --> G{"Batch IntegrityError?"}
    G -- No --> H[("Business tables")]
    G -- Yes --> I["Retry row by row<br/>inside SAVEPOINTs"]
    I -- "row fails" --> Q
    I -- "row succeeds" --> H
```

### 8.2 Ordered, dependency-aware loading

CSVs load in topological order (parents before children). Before each write, `filter_orphan_fks` checks foreign keys against the parent IDs currently in PostgreSQL, so child rows referencing missing parents are rejected rather than breaking the load.

### 8.3 Multi-layer data quality and quarantine

1. Empty strings are normalised to `None`.
2. Each row is validated with Pydantic schemas (`schema.py`).
3. Duplicate conflict keys within a batch are detected with `seen_keys`.
4. If a batch raises `IntegrityError`, the batch is retried row by row, each in its own SAVEPOINT (`session.begin_nested()`), so one bad row cannot invalidate the transaction.
5. Every rejected record is serialised to a JSON-safe payload and written to `quarantine_records` in chunks of 1,000.

### 8.4 Idempotent conditional upserts

Ingestion originally used `ON CONFLICT DO NOTHING`, which prevented duplicates but ignored legitimate changes. It now uses `ON CONFLICT DO UPDATE` with `IS DISTINCT FROM` comparisons across all non-key columns (excluding `created_at` and `updated_at`). The comparison is NULL-safe.

| Incoming record | Action |
|---|---|
| New primary key | Insert |
| Existing key, changed values | Update |
| Existing key, identical values | Skip |

Single-column and composite primary keys are both supported.

## 9. Warehouse Loading (PostgreSQL to Snowflake)

### 9.1 Snowflake environment

| Resource | Configuration |
|---|---|
| Cloud and region | AWS, Africa (Cape Town) |
| Database | `FREIGHT_DB` |
| Virtual warehouse | `FREIGHT_WH` |

| Schema | Purpose |
|---|---|
| `RAW` | Operational records extracted from PostgreSQL |
| `STAGING` | Cleaning and standardisation (dbt views) |
| `INTERMEDIATE` | Joins and reusable business logic (dbt views) |
| `MARTS` | Analytical dimension and fact tables (dbt tables) |
| `CONTROL` | Pipeline metadata and CDC watermark management |

### 9.2 Extract and load process

The `app/el` package handles extraction and loading:

| Module | Responsibility |
|---|---|
| `config.py` | Source tables, primary keys and batch sizes |
| `connections.py` | PostgreSQL and Snowflake connections |
| `extractor.py` | Dynamic schema inspection and batched extraction (up to 50,000 rows per batch) |
| `loader.py` | Target table creation, bulk loading and `MERGE` |

For each batch the loader: extracts rows, builds a DataFrame, loads it into a temporary Snowflake table with `write_pandas()`, merges it into the permanent `RAW` table, drops the temporary table and validates the result.

### 9.3 Data type mapping

| PostgreSQL | Snowflake |
|---|---|
| INTEGER | NUMBER(38,0) |
| VARCHAR / TEXT | VARCHAR |
| FLOAT | FLOAT |
| BOOLEAN | BOOLEAN |
| DATE | DATE |
| TIMESTAMP | TIMESTAMP_NTZ |
| TIMESTAMP WITH TIME ZONE | TIMESTAMP_TZ |

### 9.4 Idempotent loading with MERGE

```sql
MERGE INTO target_table AS target
USING temporary_table AS source
ON target.primary_key = source.primary_key
WHEN MATCHED AND source.updated_at > target.updated_at
    THEN UPDATE ...
WHEN NOT MATCHED
    THEN INSERT ...;
```

The SQL above illustrates the logic; the implementation generates column mappings dynamically and supports composite keys.

| Condition | Action |
|---|---|
| Record does not exist | Insert |
| Incoming record is newer | Update |
| Incoming record is unchanged | Skip |
| Incoming record is older | Skip |

Every `RAW` table also carries a Snowflake-generated `_LOADED_AT` column recording when a row was inserted or updated in the warehouse.

### 9.5 Initial load and reconciliation

| Metric | Result |
|---|---|
| Tables loaded | 14 of 14 |
| Records transferred | 549,706 |
| Row-count discrepancies | 0 |
| Full-load duration | About 88 seconds |
| Extraction batch size | 50,000 rows |

Source and target row counts matched for every table (see the [table in section 4](#4-dataset-and-scope)). Reprocessing the `customers` table did not change its row count, which verified duplicate prevention. Row-count reconciliation confirms completeness at the table level; it does not independently prove that every value matches.

### 9.6 Incremental loading strategy

The pipeline is designed for timestamp-based polling CDC:

```mermaid
flowchart TD
    A["Read last successful watermark<br/>(CONTROL schema)"] --> B["Select rows where<br/>updated_at > watermark"]
    B --> C["Extract changed rows in batches"]
    C --> D["Load and MERGE into RAW"]
    D --> E["Validate load"]
    E --> F["Advance watermark"]
```

The watermark only advances after the load and validation succeed. Persistent watermark management and end-to-end incremental testing are still pending (see [Known Limitations](#18-known-limitations-and-roadmap)).

## 10. Transformation and Dimensional Model (dbt)

### 10.1 Layers

```mermaid
flowchart LR
    RAW["RAW<br/>14 source tables"] --> STG["STAGING<br/>14 views (stg_*)"]
    STG --> INT["INTERMEDIATE<br/>2 views (int_*)"]
    INT --> MRT["MARTS<br/>14 tables (dim_*, fct_*)"]
    MRT --> OUT["BI and FastAPI"]
```

| Schema | Materialisation | Models | Purpose |
|---|---|---:|---|
| `STAGING` | View | 14 | Type casting, whitespace trimming, casing standardisation |
| `INTERMEDIATE` | View | 2 | Multi-table joins; `int_delivery_milestones` and `int_load_trips` |
| `MARTS` | Table | 14 | Analytics-ready dimensions and facts |

Views keep `STAGING` and `INTERMEDIATE` synchronised with `RAW` without duplicating storage. `MARTS` are physical tables for fast BI and API queries.

### 10.2 Dimensional model (star schema)

Six dimensions and eight facts:

```mermaid
erDiagram
    DIM_CUSTOMERS ||--o{ FCT_LOADS : ""
    DIM_ROUTES ||--o{ FCT_LOADS : ""
    DIM_DRIVERS ||--o{ FCT_TRIPS : ""
    DIM_TRUCKS ||--o{ FCT_TRIPS : ""
    DIM_TRAILERS ||--o{ FCT_TRIPS : ""
    FCT_LOADS ||--o{ FCT_TRIPS : ""
    FCT_TRIPS ||--o{ FCT_DELIVERY_EVENTS : ""
    DIM_FACILITIES ||--o{ FCT_DELIVERY_EVENTS : ""
    FCT_TRIPS ||--o{ FCT_FUEL_PURCHASES : ""
    DIM_TRUCKS ||--o{ FCT_MAINTENANCE_RECORDS : ""
    FCT_TRIPS ||--o{ FCT_SAFETY_INCIDENTS : ""
    DIM_DRIVERS ||--o{ FCT_DRIVER_MONTHLY_METRICS : ""
    DIM_TRUCKS ||--o{ FCT_TRUCK_UTILIZATION_METRICS : ""
```

| Fact table | Grain (one row per) |
|---|---|
| `fct_loads` | Load |
| `fct_trips` | Trip |
| `fct_delivery_events` | Delivery event |
| `fct_fuel_purchases` | Fuel purchase transaction |
| `fct_maintenance_records` | Maintenance record |
| `fct_safety_incidents` | Safety incident |
| `fct_driver_monthly_metrics` | Driver per month |
| `fct_truck_utilization_metrics` | Truck per reporting period |

All dimensions are **Type 1** (current state), reflecting the latest standardised record from `STAGING`.

### 10.3 Schema routing and RBAC compatibility

`FREIGHT_DBT_ROLE` has `USAGE`, `CREATE TABLE` and `CREATE VIEW` on the pre-provisioned schemas but no `CREATE SCHEMA` privilege. By default dbt concatenates target and custom schema names (for example `DEV_STAGING`), which would require creating new schemas. The custom macro `macros/generate_schema_name.sql` routes models to the exact pre-created schemas:

- `models/staging/` to `FREIGHT_DB.STAGING`
- `models/intermediate/` to `FREIGHT_DB.INTERMEDIATE`
- `models/marts/` to `FREIGHT_DB.MARTS`

### 10.4 dbt tests

`unique` and `not_null` tests on primary keys are defined in `models/marts/schema.yml` for `dim_customers`, `dim_facilities`, `dim_routes`, `dim_trailers`, `dim_trucks`, `fct_loads` and `fct_trips`.

| Metric | Result |
|---|---|
| Staging views | 14 of 14 built |
| Intermediate views | 2 of 2 built |
| Mart tables | 14 of 14 built |
| Data tests | 14 of 14 passed |
| Full `dbt build` | `PASS=44 WARN=0 ERROR=0 SKIP=0` |

Generate the dbt documentation site and lineage graph with:

```powershell
uv run dbt docs generate --project-dir . --profiles-dir "$HOME\.dbt-freight_ops"
uv run dbt docs serve --project-dir . --profiles-dir "$HOME\.dbt-freight_ops"
```

## 11. Orchestration (Airflow)

Apache Airflow 2.10.4 runs in Docker alongside PostgreSQL. Airflow's metadata tables live in the same `freight` database, which is why Alembic autogenerate is scoped (see [section 7.2](#72-schema-and-migration-governance)).

The pipeline stages Airflow coordinates:

```mermaid
flowchart LR
    A["Ingest CSVs<br/>to PostgreSQL"] --> B["Data quality<br/>and quarantine report"]
    B --> C["Extract and load<br/>to Snowflake RAW"]
    C --> D["Reconcile<br/>row counts"]
    D --> E["dbt build<br/>(models and tests)"]
    E --> F["Notify on success<br/>or failure"]
```

Airflow uses its own service identity in Snowflake (`FREIGHT_AIRFLOW_USER` with `FREIGHT_PIPELINE_ROLE`). Because every load stage is idempotent (conditional upserts and `MERGE`), reruns and backfills do not create duplicates.

## 12. Analytics API and LLM Workflow (FastAPI)

The FastAPI analytics backend runs in its own container (`docker-compose.api.yml`), separate from PostgreSQL and Airflow.

- **Analytics endpoints** query curated Snowflake data (read-only access to `RAW` and `MARTS`) through the `FREIGHT_API_USER` identity.
- **LLM tool-calling endpoints** use Groq to call governed tools over platform data.
- **Parameterised analytical SQL** uses CTEs, `NULLIF`/`COALESCE` guards for safe division, and bound parameters for dates, terminals and customer segments. Example analyses include driver net fuel margin, and customer gross revenue, detention and on-time performance.
- **Configuration** in `api/config.py` uses a standard Pydantic `BaseModel` populated from `os.getenv`, deliberately avoiding `pydantic_settings`.

Interactive API documentation (OpenAPI/Swagger) is served by FastAPI at `/docs`.

## 13. Security and Access Management

### 13.1 Service identities and roles

Each application has a dedicated Snowflake service user and role (least privilege):

| Service user | Role | Purpose |
|---|---|---|
| `FREIGHT_EL_USER` | `FREIGHT_PIPELINE_ROLE` | Python extraction and loading |
| `FREIGHT_AIRFLOW_USER` | `FREIGHT_PIPELINE_ROLE` | Orchestration |
| `FREIGHT_DBT_USER` | `FREIGHT_DBT_ROLE` | Transformations |
| `FREIGHT_API_USER` | `FREIGHT_API_ROLE` | Read-only API access |

| Role | Access |
|---|---|
| `FREIGHT_PIPELINE_ROLE` | Load into `RAW`; manage pipeline metadata in `CONTROL` |
| `FREIGHT_DBT_ROLE` | Read `RAW`; create tables and views in `STAGING`, `INTERMEDIATE`, `MARTS` |
| `FREIGHT_API_ROLE` | Read-only on `RAW` and `MARTS`, with future grants so new objects become readable automatically |

### 13.2 Authentication

All Snowflake connections use RSA key-pair (JWT) authentication instead of shared passwords. Each service holds its own private key, while the matching public key is registered in Snowflake. This supports unattended execution, independent rotation and revocation, and per-service accountability.

### 13.3 Secrets handling

- Private keys, passphrases, `.env` files and dbt profiles are never committed.
- The dbt profile lives outside the repository (`$HOME/.dbt-freight_ops`).
- Passphrases should be injected at runtime through the environment or a secrets manager.

## 14. Testing and Validation

### 14.1 Verified behaviours

| Area | Test | Result |
|---|---|---|
| Migrations | Alembic migration applies cleanly | Passed |
| CDC | Audit timestamps generated automatically | Passed |
| CDC | `created_at` preserved on update | Passed |
| CDC | `updated_at` changes only when business values change | Passed |
| CDC | Identical records do not trigger updates | Passed |
| CDC | NULL-to-value and value-to-NULL changes detected | Passed |
| Upsert | Composite primary keys handled | Passed |
| Upsert | Transaction recovery with savepoints | Passed |
| Quarantine | Payload serialisation | Passed |
| Snowflake | Key-pair authentication | Passed |
| Load | All 14 tables loaded | Passed |
| Load | Source-to-target row counts reconcile | Passed |
| Load | Reprocessing `customers` creates no duplicates | Passed |
| dbt | `dbt build` (models and tests) | 44 of 44 passed |

### 14.2 Running the tests

```bash
# Source-side CDC tests
uv run --locked python -m scripts.test_cdc_upsert
uv run --locked python -m scripts.test_cdc_source

# Snowflake connectivity
uv run --locked python -m scripts.test_snowflake_connection

# dbt models and data tests (from dbt_freight_ops/)
uv run dbt build --project-dir . --profiles-dir "$HOME/.dbt-freight_ops"
```

## 15. Data Dictionary

### 15.1 Operational tables (PostgreSQL and Snowflake `RAW`)

| Table | Description | Rows |
|---|---|---:|
| `customers` | Shipper accounts that place loads | 200 |
| `drivers` | Driver records | 150 |
| `facilities` | Terminals and delivery locations | 50 |
| `routes` | Origin-destination lanes | 58 |
| `trailers` | Trailer fleet assets | 180 |
| `trucks` | Tractor fleet assets | 120 |
| `loads` | Shipment requests | 85,410 |
| `trips` | Executions of loads by a driver, truck and trailer | 85,410 |
| `delivery_events` | Pickup and delivery milestones per trip | 170,820 |
| `fuel_purchases` | Fuel transactions | 196,442 |
| `maintenance_records` | Truck maintenance events | 2,920 |
| `safety_incidents` | Recorded safety incidents | 170 |
| `driver_monthly_metrics` | Monthly driver performance aggregates | 4,464 |
| `truck_utilization_metrics` | Truck utilisation aggregates | 3,312 |
| `quarantine_records` | Rejected payloads from ingestion (PostgreSQL only) | n/a |

All 14 business tables also carry `created_at` and `updated_at` (timezone-aware). Snowflake `RAW` tables add `_LOADED_AT`.

### 15.2 Warehouse models

| Layer | Models |
|---|---|
| `STAGING` | `stg_<table>` for each of the 14 source tables |
| `INTERMEDIATE` | `int_delivery_milestones`, `int_load_trips` |
| `MARTS` dimensions | `dim_customers`, `dim_drivers`, `dim_facilities`, `dim_routes`, `dim_trailers`, `dim_trucks` |
| `MARTS` facts | `fct_loads`, `fct_trips`, `fct_delivery_events`, `fct_fuel_purchases`, `fct_maintenance_records`, `fct_safety_incidents`, `fct_driver_monthly_metrics`, `fct_truck_utilization_metrics` |

Column-level documentation for the warehouse is generated by `dbt docs generate`, and the operational column definitions live in `app/models.py`.

## 16. Design Decisions

| Area | Decision | Rationale |
|---|---|---|
| Architecture | Dual store: PostgreSQL (OLTP) and Snowflake (OLAP) | Separates transactional integrity from analytical performance. |
| Architecture | ELT with dbt | Keeps raw data intact in the warehouse and makes transformations versioned and testable. |
| Loading | Direct PostgreSQL-to-Snowflake load, no external S3 bucket | The Snowflake connector handles Parquet staging internally, reducing infrastructure and cost. |
| Change tracking | Timestamp-based polling CDC | Lightweight; needs no logical replication setup. |
| Change tracking | Database triggers for audit timestamps | Consistent behaviour regardless of which application writes. |
| Ingestion | Conditional upserts with `IS DISTINCT FROM` | Prevents duplicates and captures real changes, and is NULL-safe. |
| Ingestion | Pydantic contracts, FK pre-checks, SAVEPOINT retries | Bad rows are isolated and quarantined without failing the batch. |
| Loading | Batch extraction (50,000 rows) | Bounded memory use. |
| Loading | Snowflake `MERGE` | Idempotent loads and safe reruns. |
| Migrations | Alembic with `include_object` whitelist | Prevents autogenerate from altering Airflow's tables in the shared database. |
| Modelling | Views for staging and intermediate, tables for marts | No duplicate storage upstream; fast queries downstream. |
| Modelling | Custom `generate_schema_name` macro | Works within least-privilege RBAC that forbids `CREATE SCHEMA`. |
| Modelling | Type 1 dimensions | Deterministic builds within current role privileges. |
| Security | Per-service identities with RSA key pairs and RBAC | Least privilege, easy rotation and clear accountability. |
| API | FastAPI in its own container | Independent deployment and scaling from the data stack. |
| API | Parameterised SQL with safe-division guards | Prevents injection and divide-by-zero errors. |

## 17. Example Inputs and Outputs

### 17.1 Reconciliation output (initial load)

| Table | PostgreSQL | Snowflake |
|---|---:|---:|
| loads | 85,410 | 85,410 |
| trips | 85,410 | 85,410 |
| delivery_events | 170,820 | 170,820 |
| fuel_purchases | 196,442 | 196,442 |
| **All 14 tables** | **549,706** | **549,706** |

### 17.2 dbt build result

```text
Done. PASS=44 WARN=0 ERROR=0 SKIP=0 TOTAL=44
```

### 17.3 Idempotent upsert behaviour

| Input | Result |
|---|---|
| New customer record | Inserted; `created_at` and `updated_at` set |
| Same customer, changed status | Updated; `updated_at` advanced, `created_at` unchanged |
| Same customer, identical values | Skipped; no timestamps change |
| Row referencing a non-existent parent | Written to `quarantine_records`, load continues |

## 18. Known Limitations and Roadmap

| Area | Current state | Next step |
|---|---|---|
| Incremental extraction | Audit timestamps, triggers and MERGE are in place, but persistent watermark management and end-to-end incremental runs are not yet verified. | Implement and test the `CONTROL` watermark table, then run an end-to-end incremental test. |
| Historical tracking | All dimensions are Type 1; no SCD Type 2 snapshots. | Add dbt snapshots for selected dimensions (for example drivers and trucks), which needs additional privileges for the dbt role. |
| dbt rigour | Mart models are full-refresh tables; tests cover primary-key `unique` and `not_null` only. | Add incremental fact models, model contracts, foreign-key `relationships` tests and accepted-value tests. |
| Reconciliation | Row counts only. | Add checksum or column-level comparisons. |
| Deletes | Polling CDC does not capture hard deletes, and multiple changes between polls collapse into one. | Introduce soft deletes or log-based CDC if needed. |
| Cloud footprint | The operational database and Airflow run locally in Docker; Snowflake is the cloud component. | Move PostgreSQL to managed hosting and add centralised logging and cost dashboards. |
| Audit baseline | Migrated rows carry baseline audit timestamps, not true event dates. | Use business-date columns for historical analysis. |

## 19. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Snowflake JWT authentication fails | Public key not registered, wrong key path, or missing passphrase | Check `SNOWFLAKE_PRIVATE_KEY_PATH`, confirm the public key is set on the service user, and supply the passphrase. |
| dbt tries to create `DEV_STAGING` and fails | Default schema naming is in effect | Ensure `macros/generate_schema_name.sql` exists and is in the dbt project. |
| dbt reports insufficient privileges | Role lacks grants on the target schema | Confirm you are using `FREIGHT_DBT_USER` and that its role has `USAGE`, `CREATE TABLE` and `CREATE VIEW` on the schema. |
| `alembic revision --autogenerate` proposes dropping Airflow tables | `include_object` filter missing or bypassed | Restore the whitelist in `alembic/env.py`, which targets `target_metadata.tables`. |
| Cannot connect to PostgreSQL | Container not running or wrong `DATABASE_URL` | Run `docker compose up -d postgres` and check host, port and credentials. |
| Tables empty when loading Snowflake | Ingestion not run first | Populate PostgreSQL before running `initial_load`. |
| Row counts differ after load | Interrupted or partial run | Rerun the load; `MERGE` makes it safe to repeat. |
| `uv sync --locked` fails | `uv.lock` out of date | Run `uv lock`, review the diff and commit it. |
| `dbt debug` cannot find a profile | Wrong `--profiles-dir` | Point it at `$HOME/.dbt-freight_ops`. |

## 20. Contributors
![dbt build](https://img.shields.io/badge/dbt_build-44%2F44_passing-2EA44F)

[Salome Gabriel Akpan](https://github.com/Sallie25), [Agwu Ekene](https://github.com/Kenn-stack), [Alli Fesomade](https://github.com/fesomadealli).

## Licence

Add a licence here (for example MIT) or state that the project is for educational use.

## Acknowledgements

Dataset: [Logistics Operations Database (2022 to 2024)](https://www.kaggle.com/datasets/yogape/logistics-operations-database) by yogape on Kaggle.
