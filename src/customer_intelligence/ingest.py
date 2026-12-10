"""Step 1 - Ingestion.

Reads the Online Retail II source and writes one columnar file,
`data/raw/transactions_raw.parquet`, that the cleaning step (pandas or Spark) reads.

Why convert to Parquet first? The source is a ~45 MB Excel workbook with two sheets.
Excel is slow to parse (minutes for 1M rows) and Spark cannot read it natively.
Parsing it once and storing typed, compressed Parquet makes every later step fast and
lets both cleaning engines start from exactly the same input.

Sources:
- ``sample``: the small synthetic CSV committed in ``data/sample/`` (used by CI and tests)
- ``local``:  ``data/raw/online_retail_II.xlsx`` already downloaded by hand
- ``uci``:    download the zip from the UCI repository, then read it as ``local``
- ``auto``:   ``local`` if the Excel file exists, otherwise ``uci``
"""

from __future__ import annotations

import logging
import shutil
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from .config import EXCEL_FILENAME, EXCEL_SHEETS, UCI_DATASET_URL, Paths, get_paths
from .schema import RAW_COLUMN_MAP, RAW_COLUMNS

log = logging.getLogger(__name__)

SOURCES = ("auto", "sample", "local", "uci")


def standardize(frame: pd.DataFrame, sheet: str) -> pd.DataFrame:
    """Rename the original headers and fix the types that Excel leaves ambiguous.

    ``Invoice`` and ``StockCode`` mix numbers and text in Excel (``489434`` vs
    ``C489449``, ``85048`` vs ``79323P``) so they are forced to strings. Customer IDs
    arrive as floats because of missing values; they become nullable integers.
    """
    missing = set(RAW_COLUMN_MAP) - set(frame.columns)
    if missing:
        raise ValueError(f"Source is missing expected columns: {sorted(missing)}")

    out = frame[list(RAW_COLUMN_MAP)].rename(columns=RAW_COLUMN_MAP)
    out["invoice"] = out["invoice"].astype(str).str.strip()
    out["stockcode"] = out["stockcode"].astype(str).str.strip()
    out["description"] = out["description"].astype("string")
    out["quantity"] = pd.to_numeric(out["quantity"]).astype("int64")
    out["invoice_date"] = pd.to_datetime(out["invoice_date"]).astype("datetime64[us]")
    out["price"] = pd.to_numeric(out["price"]).astype("float64")
    out["customer_id"] = pd.to_numeric(out["customer_id"]).round().astype("Int64")
    out["country"] = out["country"].astype("string")
    out.insert(0, "source_sheet", sheet)
    return out


def _add_row_ids(frame: pd.DataFrame) -> pd.DataFrame:
    """Give every source row a stable id (1..N) so later steps can be traced back."""
    frame = frame.reset_index(drop=True)
    frame.insert(0, "source_row_id", range(1, len(frame) + 1))
    frame["source_row_id"] = frame["source_row_id"].astype("int64")
    return frame[RAW_COLUMNS]


def read_sample(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, dtype={"Invoice": str, "StockCode": str})
    return _add_row_ids(standardize(frame, sheet="sample"))


def read_excel(path: Path) -> pd.DataFrame:
    log.info("Reading %s (both sheets). This takes a few minutes for the full file.", path)
    sheets = pd.read_excel(
        path,
        sheet_name=list(EXCEL_SHEETS),
        dtype={"Invoice": str, "StockCode": str},
        engine="openpyxl",
    )
    frames = [standardize(sheets[name], sheet=name) for name in EXCEL_SHEETS]
    return _add_row_ids(pd.concat(frames, ignore_index=True))


def download_uci(paths: Paths, url: str = UCI_DATASET_URL) -> Path:
    """Download and unzip the UCI archive into data/raw/. Returns the Excel path."""
    paths.raw_dir.mkdir(parents=True, exist_ok=True)
    archive = paths.raw_dir / "online_retail_ii.zip"
    log.info("Downloading %s", url)
    with urllib.request.urlopen(url, timeout=300) as response, open(archive, "wb") as fh:
        shutil.copyfileobj(response, fh)
    with zipfile.ZipFile(archive) as zf:
        member = next(n for n in zf.namelist() if n.endswith(EXCEL_FILENAME))
        with zf.open(member) as src, open(paths.excel_file, "wb") as dst:
            shutil.copyfileobj(src, dst)
    archive.unlink()
    return paths.excel_file


def resolve_source(source: str, paths: Paths) -> str:
    if source not in SOURCES:
        raise ValueError(f"Unknown source {source!r}; choose one of {SOURCES}")
    if source == "auto":
        return "local" if paths.excel_file.exists() else "uci"
    return source


def run(source: str = "auto", paths: Paths | None = None) -> Path:
    """Run the ingestion step and return the path of the Parquet file written."""
    paths = paths or get_paths()
    source = resolve_source(source, paths)

    if source == "sample":
        frame = read_sample(paths.sample_file)
    else:
        if source == "uci":
            download_uci(paths)
        if not paths.excel_file.exists():
            raise FileNotFoundError(
                f"{paths.excel_file} not found. Download it from the UCI repository "
                "or run the ingest step with --source uci."
            )
        frame = read_excel(paths.excel_file)

    paths.raw_dir.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(paths.raw_parquet, index=False)
    log.info("Ingested %s rows from %s -> %s", f"{len(frame):,}", source, paths.raw_parquet)
    return paths.raw_parquet
