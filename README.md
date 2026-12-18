# 🌦️ Open-Meteo Weather Data Engineering Pipeline

An end-to-end data engineering project that collects weather
observations from the [Open-Meteo API](https://open-meteo.com/), loads
them into Snowflake, and transforms them into analytics-ready datasets
with dbt. Apache Airflow orchestrates the workflow, while Docker
provides an isolated environment for the dbt execution.

> **Project focus:** API ingestion · orchestration · cloud data
> warehousing · ELT · transformation · automation

## 📌 Table of contents

-   [Overview](#-overview)
-   [Architecture](#-architecture)
-   [Technology stack](#-technology-stack)
-   [Data workflow](#-data-workflow)
-   [Data model](#-data-model)
-   [Repository structure](#-repository-structure)
-   [Prerequisites](#-prerequisites)
-   [Configuration](#-configuration)
-   [Run the project](#-run-the-project)
-   [Monitoring and validation](#-monitoring-and-validation)
-   [Security notes](#-security-notes)
-   [Possible improvements](#-possible-improvements)

## 🎯 Overview

The goal of this project is to build a repeatable pipeline for
collecting weather data for multiple cities and making it available for
analysis.

The pipeline is designed to:

1.  Retrieve weather observations from Open-Meteo.
2.  Load the collected records into a Snowflake raw table.
3.  Orchestrate ingestion and transformation tasks with Apache Airflow.
4.  Execute dbt models in a dedicated Docker container.
5.  Produce cleaned and aggregated datasets for downstream analytics.

The configured examples include cities in Tunisia and Canada, such as
Tunis, Sfax, Sousse, Kairouan, Bizerte, Fredericton, and Montreal.

## 🏗️ Architecture

``` mermaid
flowchart TD
    A[Open-Meteo API] --> B[Python ingestion script]
    B --> C[Snowflake - RAW_WEATHER_DATA]
    D[Apache Airflow] --> E[Ingestion task]
    E --> B
    E --> F[dbt transformation task]
    F --> G[Docker container - dbt-snowflake]
    G --> H[Snowflake staging and analytics models]
    C --> G
    H --> I[Analytics-ready datasets]
```

**Orchestration detail:** The Airflow DAG runs the ingestion task first.
The dbt transformation task starts only after ingestion succeeds
(`ingest_data >> transform_data`). The DAG is configured with a
20-minute schedule and `catchup=False`.

## 🧰 Technology stack

  Technology                Purpose
  ------------------------- ------------------------------------------------
  Python                    API ingestion and data loading logic
  Open-Meteo API            Weather data source
  Snowflake                 Cloud data warehouse
  SQL                       Warehouse setup and data queries
  dbt                       Data transformation and model building
  Apache Airflow            Scheduling and workflow orchestration
  Docker / Docker Compose   Containerized Airflow and dbt execution
  GitHub Actions            Continuous integration and code-quality checks

## 🔄 Data workflow

### 1. Data extraction

The Python ingestion code retrieves weather observations from Open-Meteo
for the configured cities. The warehouse table is designed to store:

-   City
-   Temperature
-   Weather description
-   Wind speed
-   Observation timestamp
-   Insertion timestamp
-   UTC offset

### 2. Raw data loading

The records are loaded into Snowflake:

`WEATHER_DB.RAW.RAW_WEATHER_DATA`

The raw layer preserves the ingested observations as the starting point
for downstream transformations.

### 3. Workflow orchestration

The Airflow DAG is defined in `dbt_core_dag.py`:

-   `ingest_data`: executes the Python ingestion function.
-   `transform_data_task`: runs dbt using the
    `ghcr.io/dbt-labs/dbt-snowflake:1.9.4` container image.

The dependency ensures that dbt runs after successful ingestion.

### 4. Transformation with dbt

The dbt project is located in `snowflake_data_project/`. It transforms
the raw weather data into structured datasets for analysis. The project
includes models/objects referenced in the warehouse queries:

-   `STG_WEATHER_DATA`
-   `DAILY_AVERAGE`
-   `WEATHER_REPORT`

The intended transformations include data cleaning, deduplication, and
daily aggregation. Consult the dbt model files for the exact SQL logic
and materialization settings.

## 🗃️ Data model

The Snowflake setup script creates the warehouse, database, schema, and
raw table.

  Object               Purpose
  -------------------- ---------------------------------
  `WEATHER_WH`         Compute warehouse
  `WEATHER_DB`         Project database
  `WEATHER_DB.RAW`     Raw and transformed data schema
  `RAW_WEATHER_DATA`   Source weather observations
  `STG_WEATHER_DATA`   Staging layer
  `DAILY_AVERAGE`      Daily aggregated weather data
  `WEATHER_REPORT`     Reporting-oriented dataset

Example queries:

``` sql
SELECT *
FROM WEATHER_DB.RAW.RAW_WEATHER_DATA;

SELECT *
FROM WEATHER_DB.RAW.STG_WEATHER_DATA;

SELECT *
FROM WEATHER_DB.RAW.DAILY_AVERAGE;

SELECT *
FROM WEATHER_DB.RAW.WEATHER_REPORT;
```

## 📁 Repository structure

``` text
OPEN_METEO_PROJECT_PIPELINE/
│
├── .github/
│   └── workflows/              # GitHub Actions workflows
│
├── docs/                       # Project documentation/assets
├── script/                     # Python ingestion scripts
├── snowflake_data_project/     # dbt project
│
├── dbt_core_dag.py             # Airflow DAG
├── docker-compose.yml          # Airflow and Docker configuration
├── snowflake_project.sql       # Snowflake setup and SQL queries
├── .env.example                # Environment variable template
└── steps.ipynb                 # Development / exploration notebook
```

## ✅ Prerequisites

Before running the project, make sure you have:

-   Docker Desktop with Docker Compose.
-   A Snowflake account and permission to create/use the required
    warehouse, database, schema, and table.
-   Python 3.11-compatible project dependencies (the Airflow image uses
    Python 3.11).
-   A dbt profile configured for the Snowflake account.
-   Access to the Open-Meteo API.

The current Compose configuration uses Windows host paths. If you run
the project on another operating system or in a different directory,
update the bind-mount paths and the environment variables accordingly.

## ⚙️ Configuration

### 1. Clone the repository

``` bash
git clone https://github.com/mohamedaminejemni28/OPEN_METEO_PROJECT_PIPELINE.git
cd OPEN_METEO_PROJECT_PIPELINE
```

### 2. Create your environment file

Copy the template:

``` bash
copy .env.example .env
```

On macOS/Linux:

``` bash
cp .env.example .env
```

Update `.env` with your own values:

``` dotenv
SNOWFLAKE_ACCOUNT=your-account-identifier
SNOWFLAKE_USER=your-username
SNOWFLAKE_TOKEN=your-token
SNOWFLAKE_WAREHOUSE=WEATHER_WH
SNOWFLAKE_DATABASE=WEATHER_DB
SNOWFLAKE_SCHEMA=RAW

HOST_PROJECT_DIR=D:/path/to/OPEN_METEO_PROJECT_PIPELINE
HOST_DBT_PROFILES_DIR=C:/Users/your-user/.dbt
DOCKER_NETWORK=weather_network
```

Use the values and authentication method supported by your Snowflake
account and the project's connector configuration. Never commit your
real `.env` file or credentials.

### 3. Configure dbt

Create or update your local dbt profile in the directory referenced by
`HOST_DBT_PROFILES_DIR`.

The profile should:

-   Use the Snowflake adapter.
-   Point to your Snowflake account, warehouse, database, and schema.
-   Use credentials supplied securely through your local environment.
-   Be readable by the dbt container.

The Airflow DAG mounts this profile directory into the dbt container at
`/root/.dbt`.

### 4. Initialize Snowflake

Review `snowflake_project.sql` and execute the required setup statements
in Snowflake. Confirm that the warehouse, database, schema, and raw
table exist before triggering the pipeline.

**Important:** Review all SQL statements before execution. Do not
blindly run development or administrative statements in a production
account. Prefer a least-privilege role over `ACCOUNTADMIN` for routine
pipeline execution.

## ▶️ Run the project

Start the services from the repository root:

``` bash
docker compose up -d
```

Check the container status:

``` bash
docker compose ps
```

Open the Airflow web interface:

<http://localhost:8080>

The Compose file starts Airflow in standalone mode. Retrieve the initial
login credentials from the Airflow container logs or the method used by
your local Airflow setup.

In the Airflow interface:

1.  Find the DAG named `weather-api-dbt-orchestrator`.
2.  Unpause the DAG if it is paused.
3.  Trigger a run manually to test the workflow.
4.  Open the DAG's task view and inspect the ingestion and dbt task
    logs.

Stop the services:

``` bash
docker compose down
```

To stop services and remove the named Airflow data volume as well (this
deletes persisted Airflow state):

``` bash
docker compose down -v
```

## 🔍 Monitoring and validation

Use the Airflow UI to inspect task states, execution history, and logs.

Validate the data in Snowflake after a successful run:

``` sql
-- Check ingested records
SELECT *
FROM WEATHER_DB.RAW.RAW_WEATHER_DATA
ORDER BY INSERTED_AT DESC;

-- Check the staging output
SELECT *
FROM WEATHER_DB.RAW.STG_WEATHER_DATA;

-- Check daily aggregates
SELECT *
FROM WEATHER_DB.RAW.DAILY_AVERAGE;

-- Check the reporting output
SELECT *
FROM WEATHER_DB.RAW.WEATHER_REPORT;
```

For a reliable production-grade pipeline, also validate record
freshness, duplicate handling, null values, expected city coverage, and
dbt test results.

## 🔐 Security notes

-   Keep `.env` out of version control.
-   Never commit Snowflake passwords, tokens, private keys, or
    `profiles.yml` containing credentials.
-   Use a dedicated Snowflake role with only the permissions required by
    the pipeline.
-   Rotate any credential that has accidentally been exposed.
-   Keep local paths and machine-specific configuration out of shared
    deployment settings.

## 🚀 Possible improvements

Potential next steps for extending the project:

-   Add explicit dbt schema tests (`not_null`, `unique`, accepted
    values, and relationships where appropriate).
-   Add freshness checks and pipeline-level data quality assertions.
-   Separate development and production Snowflake environments.
-   Add retry policies, alerting, and failure notifications in Airflow.
-   Add a dashboard (for example, Apache Superset, Power BI, or
    Streamlit) for temperature, wind, and daily weather trends.
-   Move machine-specific paths into portable configuration for easier
    deployment.
-   Add automated dbt validation to the GitHub Actions workflow.

## 👤 Author

**Mohamed Amine Jemni**\
Data Engineering

-   GitHub:
    [@mohamedaminejemni28](https://github.com/mohamedaminejemni28)
-   Project:
    [OPEN_METEO_PROJECT_PIPELINE](https://github.com/mohamedaminejemni28/OPEN_METEO_PROJECT_PIPELINE)

------------------------------------------------------------------------

If you find this project useful, feel free to ⭐ the repository or share
feedback.
