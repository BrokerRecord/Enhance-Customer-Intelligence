"""Step 2 (alternative) - Cleaning with PySpark.

Same rules as ``clean.py``, written with the Spark DataFrame API. On this dataset
(~1M rows) pandas is fast enough; the Spark version shows how the step scales out when
the data no longer fits in one machine's memory. Spark splits the data into partitions
and processes them in parallel, locally on several cores (``local[*]``) or on a cluster
with the same code.

Things that work differently from pandas, and how this module deals with them:

- **No row order.** A Spark DataFrame has no index, so "keep the first duplicate" needs
  an explicit order: a window ``row_number()`` ordered by ``source_row_id``.
- **Lazy evaluation.** Transformations only build a plan; Spark runs it when an action
  (``count``, ``write``, ``collect``) is called. ``explain()`` prints that plan.
- **Exact vs approximate quantiles.** ``percentile_approx`` is the usual choice on big
  data. ``percentile`` is exact and uses the same linear interpolation as pandas, so
  both engines give identical results here.
- **Group-level flags without a merge.** ``customer_type`` is a window aggregate over
  ``customer_id`` instead of a groupby followed by a join.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from .clean import (
    BULK_QUANTITY,
    EXTREME_VALUE_QUANTILE,
    HIGH_VALUE_QUANTILE,
    TEST_TRANSACTION_VALUE,
    WHOLESALE_UNIT_PRICE,
)
from .config import Paths, get_paths
from .schema import BUSINESS_COLUMNS, CLEAN_COLUMNS

log = logging.getLogger(__name__)


def get_spark(app_name: str = "customer-intelligence-cleaning"):
    """Create (or reuse) a local SparkSession.

    ``SPARK_MASTER`` defaults to ``local[*]`` (all cores of this machine).
    Point it at ``spark://host:7077`` to run the same job on a cluster.
    """
    from pyspark.sql import SparkSession

    return (
        SparkSession.builder.appName(app_name)
        .master(os.getenv("SPARK_MASTER", "local[*]"))
        .config("spark.driver.memory", os.getenv("SPARK_DRIVER_MEMORY", "2g"))
        .config("spark.sql.session.timeZone", "UTC")
        # Few partitions: the data is small and each shuffle partition has a fixed cost.
        .config("spark.sql.shuffle.partitions", os.getenv("SPARK_SHUFFLE_PARTITIONS", "8"))
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )


def clean(raw):
    """Apply the cleaning rules to a Spark DataFrame with the raw schema."""
    from pyspark.sql import Window
    from pyspark.sql import functions as F

    # 1. Missing customer or description
    df = raw.dropna(subset=["customer_id", "description"])

    # 2. Exact duplicates: keep the row that appears first in the source file
    first_in_group = Window.partitionBy(*BUSINESS_COLUMNS).orderBy("source_row_id")
    df = (
        df.withColumn("_rn", F.row_number().over(first_in_group))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )

    # 3. Cancelled invoices, 4. non-positive quantity or price
    df = df.filter(~F.col("invoice").startswith("C"))
    df = df.filter((F.col("quantity") > 0) & (F.col("price") > 0))

    # 5. Line amount
    df = df.withColumn("total_price", F.col("quantity") * F.col("price"))

    # 6. Outlier thresholds: one aggregation, collected to the driver as two numbers
    high, extreme = df.agg(
        F.percentile("total_price", F.lit(HIGH_VALUE_QUANTILE)).alias("high"),
        F.percentile("total_price", F.lit(EXTREME_VALUE_QUANTILE)).alias("extreme"),
    ).first()

    wholesale = (
        (F.col("total_price") > F.lit(high))
        | (F.col("quantity") > BULK_QUANTITY)
        | (F.col("price") < WHOLESALE_UNIT_PRICE)
    )
    df = df.withColumn(
        "transaction_type",
        F.when(F.col("total_price") > F.lit(extreme), "Bulk Corporate")
        .when(wholesale, "Wholesale")
        .otherwise("Regular"),
    ).withColumn(
        "is_test_transaction",
        (F.col("total_price") < TEST_TRANSACTION_VALUE) & (F.col("quantity") == 1),
    )

    by_customer = Window.partitionBy("customer_id")
    has_wholesale_line = F.max(
        (F.col("transaction_type") == "Wholesale").cast("int")
    ).over(by_customer)
    df = df.withColumn(
        "customer_type", F.when(has_wholesale_line == 1, "Wholesale").otherwise("Retail")
    )

    return df.select(*CLEAN_COLUMNS)


def run(paths: Paths | None = None) -> Path:
    paths = paths or get_paths()
    spark = get_spark()
    try:
        raw = spark.read.parquet(str(paths.raw_parquet))
        cleaned = clean(raw)
        # coalesce(1): one output file is easier to inspect; drop it for really big data.
        cleaned.orderBy("source_row_id").coalesce(1).write.mode("overwrite").parquet(
            str(paths.clean_dir)
        )
        rows = spark.read.parquet(str(paths.clean_dir)).count()
        log.info("Spark cleaning wrote %s rows -> %s", f"{rows:,}", paths.clean_dir)
    finally:
        spark.stop()
    return paths.clean_dir
