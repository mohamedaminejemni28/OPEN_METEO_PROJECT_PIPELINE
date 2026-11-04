# Airflow recovery

Open http://localhost:8080 after `docker compose up -d`.
Use `docker compose ps` to check health. The startup command removes the
webserver PID left in the persistent volume by a previous container. It
preserves the Airflow database, users, DAG history, and logs.

## Snowflake ingestion failure

The historical task log reported `250001 (08001): Fail : Network policy is required`.
After recreating the container to load the current `.env`, a fresh Snowflake
connection succeeded. The steps below apply only if this error returns.
This is a Snowflake account policy error, not an Airflow scheduling error.
The token is already passed as the password, which Snowflake supports for
programmatic access tokens.

A Snowflake administrator must apply a network policy allowing the public
outbound IP of the computer running Docker to the user named by
`SNOWFLAKE_USER` in `.env`. Check existing policies first and preserve other
required access. If this user already has a policy, update that policy
instead of replacing it. Do not allow all internet addresses.

For a user with no existing policy, the administrator can adapt this SQL
in a Snowflake worksheet (replace both placeholders before running):

```sql
CREATE NETWORK POLICY WEATHER_AIRFLOW_POLICY
  ALLOWED_IP_LIST = ('<PUBLIC_OUTBOUND_IPV4>/32');
ALTER USER "<SNOWFLAKE_USER>" SET NETWORK_POLICY = WEATHER_AIRFLOW_POLICY;
```

Reference: https://docs.snowflake.com/en/user-guide/programmatic-access-tokens

After the policy is applied, retry the failed `ingest_data` task in the
`weather-api-dbt-orchestrator` DAG. The dbt task runs after ingestion succeeds.
If credentials in `.env` change, run `docker compose up -d --force-recreate airflow`
to load them. A simple restart does not reload the container environment.

For task errors, open the task's own log in Airflow. Scheduler messages about
`max_active_runs` mean a previous DAG run is still active; they are not the
underlying task error.
