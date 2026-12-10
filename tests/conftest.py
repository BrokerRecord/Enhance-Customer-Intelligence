from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from customer_intelligence import ingest
from customer_intelligence.config import Paths
from customer_intelligence.schema import RAW_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_FILE = REPO_ROOT / "data" / "sample" / "online_retail_sample.csv"


def make_raw(rows: list[dict]) -> pd.DataFrame:
    """Build a raw frame (ingest output) from partial rows; unspecified fields get defaults."""
    defaults = {
        "source_sheet": "test",
        "invoice": "500000",
        "stockcode": "85123A",
        "description": "WHITE HANGING HEART T-LIGHT HOLDER",
        "quantity": 6,
        "invoice_date": datetime(2010, 12, 1, 8, 26),
        "price": 2.55,
        "customer_id": 17850,
        "country": "United Kingdom",
    }
    records = [{**defaults, **row} for row in rows]
    frame = pd.DataFrame(records)
    frame.insert(0, "source_row_id", range(1, len(frame) + 1))
    frame["customer_id"] = frame["customer_id"].astype("Int64")
    frame["description"] = frame["description"].astype("string")
    frame["country"] = frame["country"].astype("string")
    frame["invoice_date"] = frame["invoice_date"].astype("datetime64[us]")
    return frame[RAW_COLUMNS]


@pytest.fixture
def sample_paths(tmp_path: Path) -> Paths:
    """A temporary DATA_DIR containing a copy of the committed sample file."""
    paths = Paths(data_dir=tmp_path / "data")
    paths.sample_file.parent.mkdir(parents=True)
    paths.sample_file.write_bytes(SAMPLE_FILE.read_bytes())
    return paths


@pytest.fixture
def sample_raw(sample_paths: Paths) -> pd.DataFrame:
    return ingest.read_sample(sample_paths.sample_file)
