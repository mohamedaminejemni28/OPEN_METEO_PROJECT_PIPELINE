import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.docker.operators.docker import DockerOperator
from docker.types import Mount


# Location of ingestion scripts inside the Airflow container.
SCRIPTS_DIR = "/opt/airflow/scripts"

if SCRIPTS_DIR not in sys.path:
    sys.path.append(SCRIPTS_DIR)


def required_env(name):
    """Read a required environment variable with a clear error message."""
    value = os.environ.get(name, "").strip()

    if not value:
        raise ValueError(
            f"Missing environment variable in the Airflow container: {name}"
        )

    return value


def ingest_weather():
    """Fetch weather data and insert it into Snowflake."""
    for name in (
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_TOKEN",
    ):
        required_env(name)

    from insert_records import main

    main()


class WeatherDbtOperator(DockerOperator):
    """Configure the dbt container when the task executes."""

    def execute(self, context):
        project_dir = required_env("HOST_PROJECT_DIR")
        project_dir = project_dir.replace("\\", "/").rstrip("/")

        profiles_dir = os.environ.get(
            "HOST_DBT_PROFILES_DIR",
            "C:/Users/HP GAMING/.dbt",
        ).strip()
        profiles_dir = profiles_dir.replace("\\", "/").rstrip("/")

        if not profiles_dir:
            raise ValueError("HOST_DBT_PROFILES_DIR must not be empty.")

        self.mounts = [
            Mount(
                source=f"{project_dir}/snowflake_data_project",
                target="/usr/app",
                type="bind",
            ),
            Mount(
                source=profiles_dir,
                target="/root/.dbt",
                type="bind",
                read_only=True,
            ),
        ]

        self.network_mode = (
            os.environ.get("DOCKER_NETWORK", "").strip() or "bridge"
        )

        self.environment = {
            "DBT_PROFILES_DIR": "/root/.dbt",
            "SNOWFLAKE_ACCOUNT": required_env("SNOWFLAKE_ACCOUNT"),
            "SNOWFLAKE_USER": required_env("SNOWFLAKE_USER"),
            "SNOWFLAKE_WAREHOUSE": os.environ.get(
                "SNOWFLAKE_WAREHOUSE", "WEATHER_WH"
            ),
            "SNOWFLAKE_DATABASE": os.environ.get(
                "SNOWFLAKE_DATABASE", "WEATHER_DB"
            ),
            "SNOWFLAKE_SCHEMA": os.environ.get(
                "SNOWFLAKE_SCHEMA", "RAW"
            ),
        }

        # Keep the token out of the operator's public environment field.
        self._private_environment = {
            "SNOWFLAKE_TOKEN": required_env("SNOWFLAKE_TOKEN"),
        }

        return super().execute(context)


with DAG(
    dag_id="weather-api-dbt-orchestrator",
    description="Load weather data into Snowflake and run dbt transformations.",
    start_date=datetime(2026, 4, 9),
    schedule=timedelta(minutes=20),
    catchup=False,
    max_active_runs=1,
) as dag:

    ingest_data = PythonOperator(
        task_id="ingest_data",
        python_callable=ingest_weather,
    )

    transform_data = WeatherDbtOperator(
        task_id="transform_data_task",
        image="ghcr.io/dbt-labs/dbt-snowflake:1.9.latest",
        command=["build"],
        working_dir="/usr/app",
        mounts=[],
        environment={},
        network_mode="bridge",
        mount_tmp_dir=False,
        docker_url="unix://var/run/docker.sock",
        auto_remove="success",
    )

    # Run dbt only after weather ingestion succeeds.
    ingest_data >> transform_data