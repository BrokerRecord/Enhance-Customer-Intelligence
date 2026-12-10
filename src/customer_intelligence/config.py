"""Runtime configuration, read from environment variables.

Every setting has a default that works for a local run from the repository root,
so `python -m customer_intelligence ingest --source sample` works out of the box.
Inside Docker the same variables are set by docker-compose.yml.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

UCI_DATASET_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EXCEL_FILENAME = "online_retail_II.xlsx"
EXCEL_SHEETS = ("Year 2009-2010", "Year 2010-2011")

RAW_FILENAME = "transactions_raw.parquet"
CLEAN_DIRNAME = "transactions_clean"


def _project_root() -> Path:
    # src/customer_intelligence/config.py -> repository root
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    data_dir: Path

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def sample_file(self) -> Path:
        return self.data_dir / "sample" / "online_retail_sample.csv"

    @property
    def excel_file(self) -> Path:
        return self.raw_dir / EXCEL_FILENAME

    @property
    def raw_parquet(self) -> Path:
        return self.raw_dir / RAW_FILENAME

    @property
    def clean_dir(self) -> Path:
        return self.processed_dir / CLEAN_DIRNAME


def get_paths() -> Paths:
    return Paths(data_dir=Path(os.getenv("DATA_DIR", _project_root() / "data")))


@dataclass(frozen=True)
class WarehouseConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str

    @property
    def conninfo(self) -> str:
        return (
            f"host={self.host} port={self.port} dbname={self.dbname} "
            f"user={self.user} password={self.password}"
        )


def get_warehouse_config() -> WarehouseConfig:
    return WarehouseConfig(
        host=os.getenv("WAREHOUSE_HOST", "localhost"),
        port=int(os.getenv("WAREHOUSE_PORT", "5432")),
        dbname=os.getenv("WAREHOUSE_DB", "warehouse"),
        user=os.getenv("WAREHOUSE_USER", "warehouse"),
        password=os.getenv("WAREHOUSE_PASSWORD", "warehouse"),
    )
