"""Step 2 - Cleaning with pandas.

Applies the rules of ``notebooks/01_data_cleaning.ipynb`` as small, testable functions.
``spark_clean.py`` implements the same rules with PySpark; ``tests/test_spark_clean.py``
checks that both engines produce identical output.

Rules, in order:
1. drop rows without ``customer_id`` or ``description``
2. drop exact duplicates on the eight business columns (keep the first occurrence)
3. drop cancelled invoices (invoice number starting with ``C``)
4. drop rows with ``quantity <= 0`` or ``price <= 0``
5. compute ``total_price = quantity * price``
6. flag outliers instead of dropping them:
   - ``transaction_type``: ``Bulk Corporate`` above the 99.9th percentile of
     ``total_price``; otherwise ``Wholesale`` above the 99th percentile, for more than
     200 units, or for a unit price under 1; otherwise ``Regular``
   - ``is_test_transaction``: a single unit worth less than 1
   - ``customer_type``: ``Wholesale`` if the customer has at least one ``Wholesale``
     line, otherwise ``Retail`` (``Bulk Corporate`` lines do not count, as in the notebook)

Calendar attributes (year, month, weekday...) are no longer computed here: they live in
the ``dim_date`` table built by dbt.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import Paths, get_paths
from .schema import BUSINESS_COLUMNS, CLEAN_COLUMNS

log = logging.getLogger(__name__)

HIGH_VALUE_QUANTILE = 0.99
EXTREME_VALUE_QUANTILE = 0.999
BULK_QUANTITY = 200
WHOLESALE_UNIT_PRICE = 1.0
TEST_TRANSACTION_VALUE = 1.0


@dataclass(frozen=True)
class Thresholds:
    high_value: float
    extreme_value: float


def drop_missing(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.dropna(subset=["customer_id", "description"])


def drop_duplicates(frame: pd.DataFrame) -> pd.DataFrame:
    # Sort by source_row_id so "first occurrence" means first in the source file.
    return frame.sort_values("source_row_id").drop_duplicates(subset=BUSINESS_COLUMNS, keep="first")


def drop_cancelled(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[~frame["invoice"].astype(str).str.startswith("C")]


def drop_invalid_amounts(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[(frame["quantity"] > 0) & (frame["price"] > 0)]


def add_total_price(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.assign(total_price=frame["quantity"] * frame["price"])


def compute_thresholds(frame: pd.DataFrame) -> Thresholds:
    return Thresholds(
        high_value=float(frame["total_price"].quantile(HIGH_VALUE_QUANTILE)),
        extreme_value=float(frame["total_price"].quantile(EXTREME_VALUE_QUANTILE)),
    )


def flag_transactions(frame: pd.DataFrame, thresholds: Thresholds) -> pd.DataFrame:
    total, qty, price = frame["total_price"], frame["quantity"], frame["price"]
    wholesale = (total > thresholds.high_value) | (qty > BULK_QUANTITY) | (
        price < WHOLESALE_UNIT_PRICE
    )
    transaction_type = pd.Series("Regular", index=frame.index)
    transaction_type[wholesale] = "Wholesale"
    transaction_type[total > thresholds.extreme_value] = "Bulk Corporate"

    is_test = (total < TEST_TRANSACTION_VALUE) & (qty == 1)
    return frame.assign(transaction_type=transaction_type, is_test_transaction=is_test)


def add_customer_type(frame: pd.DataFrame) -> pd.DataFrame:
    is_wholesale = frame["transaction_type"] == "Wholesale"
    wholesale_customers = frame.loc[is_wholesale, "customer_id"].unique()
    customer_type = frame["customer_id"].isin(wholesale_customers).map(
        {True: "Wholesale", False: "Retail"}
    )
    return frame.assign(customer_type=customer_type)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Apply every cleaning rule to a raw frame (output of the ingest step)."""
    frame = drop_missing(raw)
    frame = drop_duplicates(frame)
    frame = drop_cancelled(frame)
    frame = drop_invalid_amounts(frame)
    frame = add_total_price(frame)
    frame = flag_transactions(frame, compute_thresholds(frame))
    frame = add_customer_type(frame)

    frame = frame.astype(
        {
            "customer_id": "int64",
            "description": "string",
            "country": "string",
            "transaction_type": "string",
            "customer_type": "string",
            "is_test_transaction": "bool",
        }
    )
    return frame[CLEAN_COLUMNS].sort_values("source_row_id").reset_index(drop=True)


def write_clean(frame: pd.DataFrame, out_dir: Path) -> Path:
    """Write the cleaned data as a Parquet *directory*, the same layout Spark produces,
    so the load step does not care which engine ran."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*"):
        old.unlink()
    target = out_dir / "part-00000.parquet"
    frame.to_parquet(target, index=False)
    return out_dir


def summarize(frame: pd.DataFrame) -> dict[str, float]:
    return {
        "rows": len(frame),
        "customers": frame["customer_id"].nunique(),
        "products": frame["stockcode"].nunique(),
        "countries": frame["country"].nunique(),
        "revenue": round(float(frame["total_price"].sum()), 2),
    }


def run(paths: Paths | None = None) -> Path:
    paths = paths or get_paths()
    raw = pd.read_parquet(paths.raw_parquet)
    cleaned = clean(raw)
    write_clean(cleaned, paths.clean_dir)
    log.info("Cleaned %s -> %s rows. Summary: %s", f"{len(raw):,}", f"{len(cleaned):,}",
             summarize(cleaned))
    return paths.clean_dir
