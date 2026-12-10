"""Integration test: load into a real Postgres. Skipped unless WAREHOUSE_HOST is set."""

from __future__ import annotations

import os

import pandas as pd
import psycopg
import pytest

from customer_intelligence import clean, ingest, load
from customer_intelligence.config import get_warehouse_config

pytestmark = pytest.mark.integration

if not os.getenv("WAREHOUSE_HOST"):
    pytest.skip("set WAREHOUSE_HOST to run Postgres integration tests", allow_module_level=True)


def test_iter_csv_chunks_splits_rows():
    frame = pd.DataFrame({"a": range(5)})
    chunks = list(load.iter_csv_chunks(frame, chunk_rows=2))
    assert len(chunks) == 3
    assert "".join(chunks).splitlines() == ["0", "1", "2", "3", "4"]


def test_load_is_a_repeatable_full_refresh(sample_paths):
    ingest.run(source="sample", paths=sample_paths)
    clean.run(paths=sample_paths)
    expected = pd.read_parquet(sample_paths.clean_dir)
    config = get_warehouse_config()

    # Loading twice must not duplicate rows (TRUNCATE + COPY in one transaction)
    load.run(paths=sample_paths, config=config, engine="pandas")
    rows = load.run(paths=sample_paths, config=config, engine="pandas")
    assert rows == len(expected)

    with psycopg.connect(config.conninfo) as conn:
        count, revenue = conn.execute(
            f"select count(*), sum(total_price) from {load.TABLE}").fetchone()
        last_audit = conn.execute(
            f"select row_count, engine from {load.AUDIT_TABLE} order by load_id desc limit 1"
        ).fetchone()

    assert count == len(expected)
    assert float(revenue) == pytest.approx(expected["total_price"].sum(), abs=0.05)
    assert last_audit == (len(expected), "pandas")
