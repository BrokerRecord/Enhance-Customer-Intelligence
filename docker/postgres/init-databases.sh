# Runs once, the first time the Postgres container starts with an empty volume.
# Creates two databases on the same server:
#   - airflow   : Airflow's own metadata (DAG runs, task states, ...)
#   - warehouse : the analytics warehouse (raw data loaded by Python + dbt models)
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<-SQL
    CREATE ROLE ${AIRFLOW_DB_USER} LOGIN PASSWORD '${AIRFLOW_DB_PASSWORD}';
    CREATE DATABASE airflow OWNER ${AIRFLOW_DB_USER};

    CREATE ROLE ${WAREHOUSE_USER} LOGIN PASSWORD '${WAREHOUSE_PASSWORD}';
    CREATE DATABASE ${WAREHOUSE_DB} OWNER ${WAREHOUSE_USER};
SQL

# Postgres 15+ no longer lets every role create objects in "public".
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname airflow \
    -c "GRANT ALL ON SCHEMA public TO ${AIRFLOW_DB_USER};"
