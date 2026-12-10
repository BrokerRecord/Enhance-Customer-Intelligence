"""Step 3 - Loading into the Postgres warehouse.

Writes the cleaned Parquet data to ``raw.transactions_clean``, the table dbt reads as a
*source*. The load is a full refresh done in one transaction:

    BEGIN; TRUNCATE; COPY ...; INSERT INTO raw.load_audit ...; COMMIT;

so readers (dbt, Power BI) see either the previous load or the new one, never a
half-loaded table. ``COPY`` is Postgres' bulk-load command, far faster than row-by-row
``INSERT`` statements for hundreds of thousands of rows.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

import pandas as pd
import psycopg

from .config import Paths, WarehouseConfig, get_paths, get_warehouse_config
from .schema import CLEAN_COLUMNS

log = logging.getLogger(__name__)

RAW_SCHEMA = "raw"
TABLE = f"{RAW_SCHEMA}.transactions_clean"
AUDIT_TABLE = f"{RAW_SCHEMA}.load_audit"
COPY_CHUNK_ROWS = 100_000

DDL = f"""
CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA};

CREATE TABLE IF NOT EXISTS {TABLE} (
    source_row_id        BIGINT        PRIMARY KEY,
    source_sheet         TEXT          NOT NULL,
    invoice              TEXT          NOT NULL,
    stockcode            TEXT          NOT NULL,
    description          TEXT          NOT NULL,
    quantity             INTEGER       NOT NULL,
    invoice_date         TIMESTAMP     NOT NULL,
    price                NUMERIC(12,3) NOT NULL,
    customer_id          INTEGER       NOT NULL,
    country              TEXT          NOT NULL,
    total_price          NUMERIC(14,3) NOT NULL,
    transaction_type     TEXT          NOT NULL,
    is_test_transaction  BOOLEAN       NOT NULL,
    customer_type        TEXT          NOT NULL,
    _loaded_at           TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {AUDIT_TABLE} (
    load_id      BIGSERIAL    PRIMARY KEY,
    loaded_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    row_count    BIGINT       NOT NULL,
    revenue      NUMERIC(16,2) NOT NULL,
    engine       TEXT
);
"""


def read_clean(clean_dir: Path) -> pd.DataFrame:
    frame = pd.read_parquet(clean_dir)
    missing = set(CLEAN_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError(f"Cleaned data is missing columns: {sorted(missing)}")
    return frame[CLEAN_COLUMNS]


def iter_csv_chunks(frame: pd.DataFrame, chunk_rows: int = COPY_CHUNK_ROWS):
    """Yield the frame as CSV text, chunk by chunk, to stream into COPY."""
    for start in range(0, len(frame), chunk_rows):
        buffer = io.StringIO()
        frame.iloc[start : start + chunk_rows].to_csv(
            buffer, index=False, header=False, date_format="%Y-%m-%d %H:%M:%S"
        )
        yield buffer.getvalue()


def load(frame: pd.DataFrame, config: WarehouseConfig, engine: str | None = None) -> int:
    columns = ", ".join(CLEAN_COLUMNS)
    with psycopg.connect(config.conninfo) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL)
            cur.execute(f"TRUNCATE {TABLE}")
            with cur.copy(f"COPY {TABLE} ({columns}) FROM STDIN WITH (FORMAT csv)") as copy:
                for chunk in iter_csv_chunks(frame):
                    copy.write(chunk)
            cur.execute(f"SELECT count(*), coalesce(sum(total_price), 0) FROM {TABLE}")
            row_count, revenue = cur.fetchone()
            cur.execute(
                f"INSERT INTO {AUDIT_TABLE} (row_count, revenue, engine) VALUES (%s, %s, %s)",
                (row_count, revenue, engine),
            )
        conn.commit()

    if row_count != len(frame):
        raise RuntimeError(f"Loaded {row_count} rows but the input had {len(frame)}")
    return row_count


def run(
    paths: Paths | None = None,
    config: WarehouseConfig | None = None,
    engine: str | None = None,
) -> int:
    paths = paths or get_paths()
    config = config or get_warehouse_config()
    frame = read_clean(paths.clean_dir)
    rows = load(frame, config, engine=engine)
    log.info("Loaded %s rows into %s on %s/%s", f"{rows:,}", TABLE, config.host, config.dbname)
    return rows
