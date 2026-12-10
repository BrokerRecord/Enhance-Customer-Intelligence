# Airflow image for the Customer Intelligence pipeline.
#
# Airflow itself, the pipeline code and dbt each get their own Python environment.
# Their dependencies would otherwise clash (Airflow pins hundreds of packages through its
# constraints file). The DAG calls the other two through their full paths:
#   /opt/pipeline/bin/python -m customer_intelligence ...
#   /opt/dbt/bin/dbt build ...
ARG AIRFLOW_VERSION=3.1.8
ARG PYTHON_VERSION=3.12

# Spark runs on the JVM, so PySpark needs a Java runtime (Spark 4 requires Java 17+).
# Copying it from the official Temurin image avoids apt and works on amd64 and arm64.
FROM eclipse-temurin:17-jre AS java

FROM apache/airflow:${AIRFLOW_VERSION}-python${PYTHON_VERSION}

COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
ENV PATH="${JAVA_HOME}/bin:${PATH}"

USER root
RUN mkdir -p /opt/pipeline /opt/dbt && chown airflow:0 /opt/pipeline /opt/dbt

USER airflow

# dbt in its own virtualenv
RUN python -m venv /opt/dbt \
 && /opt/dbt/bin/pip install --no-cache-dir "dbt-core~=1.11.0" "dbt-postgres~=1.11.0"

# Pipeline package (pandas, pyarrow, psycopg, pyspark) in its own virtualenv.
# The source is also mounted at /opt/airflow/project/src by docker-compose and put first
# on PYTHONPATH, so code edits are picked up without rebuilding the image.
COPY --chown=airflow:0 pyproject.toml README.md LICENSE /tmp/pipeline/
COPY --chown=airflow:0 src /tmp/pipeline/src
RUN python -m venv /opt/pipeline \
 && /opt/pipeline/bin/pip install --no-cache-dir "/tmp/pipeline[spark]" \
 && rm -rf /tmp/pipeline
