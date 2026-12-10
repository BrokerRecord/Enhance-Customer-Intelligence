"""DAG integrity: the Airflow file imports and wires the tasks as intended.

Skipped when Airflow is not installed (CI runs it in a dedicated job).
"""

from __future__ import annotations

from pathlib import Path

import pytest

# Import a submodule, not just "airflow": the repository's own airflow/ folder would
# otherwise be picked up as an empty namespace package when Airflow is not installed.
DagBag = pytest.importorskip("airflow.models.dagbag").DagBag

DAGS_DIR = Path(__file__).resolve().parents[1] / "airflow" / "dags"
DAG_ID = "customer_intelligence_pipeline"


@pytest.fixture(scope="module")
def dag():
    bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False)
    assert bag.import_errors == {}, bag.import_errors
    return bag.get_dag(DAG_ID)


def test_dag_is_loaded(dag):
    assert dag is not None
    assert dag.schedule is None or dag.timetable.summary in ("None", None)


def test_task_graph(dag):
    def downstream(task_id):
        return {t.task_id for t in dag.get_task(task_id).downstream_list}

    assert downstream("ingest") == {"choose_cleaning_engine"}
    assert downstream("choose_cleaning_engine") == {"clean_pandas", "clean_spark"}
    assert downstream("clean_pandas") == {"load_warehouse"}
    assert downstream("clean_spark") == {"load_warehouse"}
    assert downstream("load_warehouse") == {"dbt_build"}
    assert dag.get_task("load_warehouse").trigger_rule == "none_failed_min_one_success"


def test_params(dag):
    assert dag.params["cleaning_engine"] == "pandas"
    assert dag.params["source"] == "auto"
