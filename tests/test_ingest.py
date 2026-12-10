from __future__ import annotations

import pandas as pd
import pytest

from customer_intelligence import ingest
from customer_intelligence.config import EXCEL_SHEETS, Paths
from customer_intelligence.schema import RAW_COLUMNS


def test_sample_ingest_writes_parquet_with_raw_schema(sample_paths: Paths):
    out = ingest.run(source="sample", paths=sample_paths)

    frame = pd.read_parquet(out)
    assert list(frame.columns) == RAW_COLUMNS
    assert len(frame) > 1000
    assert frame["source_row_id"].tolist() == list(range(1, len(frame) + 1))


def test_standardize_types(sample_raw: pd.DataFrame):
    assert sample_raw["invoice"].map(type).eq(str).all()
    assert sample_raw["stockcode"].map(type).eq(str).all()
    assert str(sample_raw["customer_id"].dtype) == "Int64"
    assert sample_raw["customer_id"].isna().any(), "sample should contain guest checkouts"
    assert pd.api.types.is_datetime64_any_dtype(sample_raw["invoice_date"])


def test_standardize_rejects_missing_columns():
    with pytest.raises(ValueError, match="Customer ID"):
        ingest.standardize(pd.DataFrame({"Invoice": ["1"]}).assign(
            StockCode="A", Description="d", Quantity=1, InvoiceDate="2010-01-01",
            Price=1.0, Country="UK"), sheet="x")


def test_excel_ingest_combines_both_sheets(tmp_path):
    """Write a tiny workbook with the two real sheet names and read it back."""
    paths = Paths(data_dir=tmp_path)
    paths.raw_dir.mkdir(parents=True)
    columns = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price",
               "Customer ID", "Country"]
    sheet_a = pd.DataFrame([[489434, 85048, "GLASS BALL", 12, "2009-12-01 07:45", 6.95,
                             13085.0, "United Kingdom"]], columns=columns)
    sheet_b = pd.DataFrame([["C539001", "79323P", "PINK CHERRY LIGHTS", -1, "2010-12-15 10:00",
                             6.75, None, "France"]], columns=columns)
    with pd.ExcelWriter(paths.excel_file) as writer:
        sheet_a.to_excel(writer, sheet_name=EXCEL_SHEETS[0], index=False)
        sheet_b.to_excel(writer, sheet_name=EXCEL_SHEETS[1], index=False)

    frame = pd.read_parquet(ingest.run(source="auto", paths=paths))

    assert frame["source_sheet"].tolist() == list(EXCEL_SHEETS)
    assert frame["invoice"].tolist() == ["489434", "C539001"]
    assert frame["stockcode"].tolist() == ["85048", "79323P"]
    assert frame["customer_id"].iloc[0] == 13085
    assert pd.isna(frame["customer_id"].iloc[1])


def test_auto_source_falls_back_to_uci_when_excel_missing(tmp_path):
    assert ingest.resolve_source("auto", Paths(data_dir=tmp_path)) == "uci"


def test_unknown_source_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        ingest.resolve_source("ftp", Paths(data_dir=tmp_path))
