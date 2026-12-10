"""Customer Intelligence pipeline: ingest -> clean (pandas or Spark) -> load -> dbt.

    ingest ─> choose_cleaning_engine ─┬─> clean_pandas ─┬─> load_warehouse ─> dbt_build
                                      └─> clean_spark  ─┘

Each task calls the pipeline CLI or dbt in its own virtualenv (see airflow/Dockerfile),
so this file only describes *what* runs and in which order. The steps exchange data
through files in DATA_DIR and through the warehouse, not through XCom, which suits
large datasets.

Trigger it from the UI with "Trigger DAG w/ config" to choose:
    source           auto | sample | local | uci   (see customer_intelligence/ingest.py)
    cleaning_engine  pandas | spark
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, task

PIPELINE = "/opt/pipeline/bin/python -m customer_intelligence"
DBT = "/opt/dbt/bin/dbt"

default_args = {
    "owner": "customer-intelligence",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="customer_intelligence_pipeline",
    description="Online Retail II: ingest, clean, load to Postgres, then dbt star schema + tests",
    doc_md=__doc__,
    start_date=datetime(2024, 1, 1),
    # The source is a static historical file, so the DAG runs on demand. Use "@daily"
    # for a source that receives new data every day.
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["customer-intelligence", "dbt", "spark"],
    params={
        "source": Param(
            "auto",
            enum=["auto", "sample", "local", "uci"],
            description="auto = data/raw/online_retail_II.xlsx if present, else download from UCI",
        ),
        "cleaning_engine": Param("pandas", enum=["pandas", "spark"]),
    },
) as dag:
    ingest = BashOperator(
        task_id="ingest",
        bash_command=f"{PIPELINE} ingest --source {{{{ params.source }}}}",
        execution_timeout=timedelta(minutes=30),
    )

    @task.branch(task_id="choose_cleaning_engine")
    def choose_cleaning_engine(**context) -> str:
        """Return the task_id of the cleaning task to run; the other one is skipped."""
        return f"clean_{context['params']['cleaning_engine']}"

    clean_pandas = BashOperator(
        task_id="clean_pandas",
        bash_command=f"{PIPELINE} clean --engine pandas",
        execution_timeout=timedelta(minutes=20),
    )

    clean_spark = BashOperator(
        task_id="clean_spark",
        bash_command=f"{PIPELINE} clean --engine spark",
        execution_timeout=timedelta(minutes=30),
    )

    load_warehouse = BashOperator(
        task_id="load_warehouse",
        bash_command=f"{PIPELINE} load --engine {{{{ params.cleaning_engine }}}}",
        # One of the two cleaning tasks is always skipped; run if the other succeeded.
        trigger_rule="none_failed_min_one_success",
        execution_timeout=timedelta(minutes=20),
    )

    # `dbt build` runs models, unit tests, seeds and data tests in dependency order.
    # A failing test stops the models built on top of it.
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} build --project-dir $DBT_PROJECT_DIR --profiles-dir $DBT_PROFILES_DIR",
        execution_timeout=timedelta(minutes=30),
    )

    ingest >> choose_cleaning_engine() >> [clean_pandas, clean_spark] >> load_warehouse
    load_warehouse >> dbt_build
