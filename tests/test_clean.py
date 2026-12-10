"""Unit tests for the pandas cleaning rules (one rule per test)."""

from __future__ import annotations

import pandas as pd
import pytest
from conftest import make_raw

from customer_intelligence import clean
from customer_intelligence.clean import Thresholds
from customer_intelligence.schema import CLEAN_COLUMNS, CUSTOMER_TYPES, TRANSACTION_TYPES


def test_drops_rows_without_customer_or_description():
    raw = make_raw([{}, {"customer_id": pd.NA}, {"description": pd.NA}])
    assert clean.drop_missing(raw)["source_row_id"].tolist() == [1]


def test_drops_exact_duplicates_and_keeps_first_occurrence():
    raw = make_raw([{}, {"quantity": 12}, {}])  # rows 1 and 3 are identical
    assert clean.drop_duplicates(raw)["source_row_id"].tolist() == [1, 2]


def test_rows_differing_only_by_source_metadata_are_duplicates():
    raw = make_raw([{"source_sheet": "Year 2009-2010"}, {"source_sheet": "Year 2010-2011"}])
    assert len(clean.drop_duplicates(raw)) == 1


def test_drops_cancelled_invoices():
    raw = make_raw([{"invoice": "500001"}, {"invoice": "C500001", "quantity": -6}])
    assert clean.drop_cancelled(raw)["invoice"].tolist() == ["500001"]


@pytest.mark.parametrize("field,value", [("quantity", 0), ("quantity", -3), ("price", 0.0),
                                         ("price", -11062.06)])
def test_drops_non_positive_quantity_or_price(field, value):
    raw = make_raw([{}, {field: value}])
    assert clean.drop_invalid_amounts(raw)["source_row_id"].tolist() == [1]


def test_total_price_is_quantity_times_price():
    out = clean.add_total_price(make_raw([{"quantity": 4, "price": 2.5}]))
    assert out["total_price"].iloc[0] == pytest.approx(10.0)


def test_transaction_type_rules():
    frame = clean.add_total_price(make_raw([
        {"quantity": 2, "price": 3.0},       # 6     -> Regular
        {"quantity": 2, "price": 0.85},      # cheap unit price -> Wholesale
        {"quantity": 240, "price": 1.25},    # > 200 units -> Wholesale
        {"quantity": 50, "price": 4.0},      # 200 > high threshold -> Wholesale
        {"quantity": 100, "price": 12.0},    # 1200 > extreme threshold -> Bulk Corporate
    ]))
    out = clean.flag_transactions(frame, Thresholds(high_value=150.0, extreme_value=1000.0))
    assert out["transaction_type"].tolist() == [
        "Regular", "Wholesale", "Wholesale", "Wholesale", "Bulk Corporate"]


def test_test_transaction_flag():
    frame = clean.add_total_price(make_raw([
        {"quantity": 1, "price": 0.42},   # single cheap item -> test
        {"quantity": 2, "price": 0.42},   # two items -> not test
        {"quantity": 1, "price": 1.00},   # exactly 1.00 -> not test
    ]))
    out = clean.flag_transactions(frame, Thresholds(1e9, 1e9))
    assert out["is_test_transaction"].tolist() == [True, False, False]


def test_customer_type_is_wholesale_if_any_wholesale_line():
    frame = make_raw([
        {"customer_id": 1}, {"customer_id": 1},
        {"customer_id": 2}, {"customer_id": 3},
    ]).assign(transaction_type=["Regular", "Wholesale", "Regular", "Bulk Corporate"])
    out = clean.add_customer_type(frame)
    # Bulk Corporate lines do not make a customer Wholesale (same as notebook 01)
    assert out["customer_type"].tolist() == ["Wholesale", "Wholesale", "Retail", "Retail"]


def test_thresholds_use_pandas_linear_quantiles():
    frame = pd.DataFrame({"total_price": [float(v) for v in range(1, 101)]})
    t = clean.compute_thresholds(frame)
    assert t.high_value == pytest.approx(99.01)
    assert t.extreme_value == pytest.approx(99.901)


def test_clean_on_sample_meets_output_contract(sample_raw):
    out = clean.clean(sample_raw)

    assert list(out.columns) == CLEAN_COLUMNS
    assert 0 < len(out) < len(sample_raw)
    assert out["source_row_id"].is_unique
    assert out["customer_id"].notna().all() and out["description"].notna().all()
    assert not out["invoice"].str.startswith("C").any()
    assert (out["quantity"] > 0).all() and (out["price"] > 0).all()
    assert set(out["transaction_type"]) <= set(TRANSACTION_TYPES)
    assert set(out["customer_type"]) <= set(CUSTOMER_TYPES)
    assert not out.duplicated(subset=clean.BUSINESS_COLUMNS).any()
    # one customer_type per customer
    assert out.groupby("customer_id")["customer_type"].nunique().max() == 1


def test_clean_is_idempotent(sample_raw):
    once = clean.clean(sample_raw)
    twice = clean.clean(once[sample_raw.columns])
    pd.testing.assert_frame_equal(once[["source_row_id"]], twice[["source_row_id"]])


def test_run_writes_parquet_directory(sample_paths):
    from customer_intelligence import ingest

    ingest.run(source="sample", paths=sample_paths)
    out_dir = clean.run(paths=sample_paths)

    files = list(out_dir.glob("*.parquet"))
    assert len(files) == 1
    assert list(pd.read_parquet(out_dir).columns) == CLEAN_COLUMNS
