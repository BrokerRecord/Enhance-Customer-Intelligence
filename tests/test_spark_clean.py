"""PySpark cleaning must produce exactly the same rows and values as pandas."""

from __future__ import annotations

import shutil

import pandas as pd
import pytest

pytest.importorskip("pyspark")
if shutil.which("java") is None:
    pytest.skip("PySpark needs a Java runtime", allow_module_level=True)

from customer_intelligence import clean, ingest, spark_clean  # noqa: E402
from customer_intelligence.schema import CLEAN_COLUMNS  # noqa: E402

pytestmark = pytest.mark.spark


@pytest.fixture(scope="module")
def spark():
    session = spark_clean.get_spark("customer-intelligence-tests")
    yield session
    session.stop()


def _normalize(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame[CLEAN_COLUMNS].sort_values("source_row_id").reset_index(drop=True)
    return frame.astype({
        "customer_id": "int64", "quantity": "int64", "is_test_transaction": "bool",
        "description": "string", "country": "string", "transaction_type": "string",
        "customer_type": "string", "invoice": "string", "stockcode": "string",
        "source_sheet": "string", "invoice_date": "datetime64[us]",
    })


def test_spark_matches_pandas_on_sample(spark, sample_paths):
    raw_path = ingest.run(source="sample", paths=sample_paths)
    expected = _normalize(clean.clean(pd.read_parquet(raw_path)))

    actual = _normalize(spark_clean.clean(spark.read.parquet(str(raw_path))).toPandas())

    assert len(actual) == len(expected)
    pd.testing.assert_frame_equal(actual, expected, check_exact=False, rtol=1e-9)


def test_spark_run_writes_readable_parquet(spark, sample_paths):
    ingest.run(source="sample", paths=sample_paths)
    out_dir = spark_clean.run(paths=sample_paths)

    frame = pd.read_parquet(out_dir)  # pandas can read Spark's output directory
    assert list(frame.columns) == CLEAN_COLUMNS
    assert frame["source_row_id"].is_unique
