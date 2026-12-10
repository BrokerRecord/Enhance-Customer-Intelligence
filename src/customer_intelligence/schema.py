"""Column contracts shared by the ingest, clean (pandas and Spark) and load steps."""

from __future__ import annotations

# Original Excel headers -> snake_case names used everywhere downstream.
RAW_COLUMN_MAP = {
    "Invoice": "invoice",
    "StockCode": "stockcode",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}

# The eight business columns. Duplicates are detected on exactly these.
BUSINESS_COLUMNS = list(RAW_COLUMN_MAP.values())

# Output of the ingest step (data/raw/transactions_raw.parquet).
RAW_COLUMNS = ["source_row_id", "source_sheet", *BUSINESS_COLUMNS]

# Output of the cleaning step, in this order, for both engines.
CLEAN_COLUMNS = [
    "source_row_id",
    "source_sheet",
    "invoice",
    "stockcode",
    "description",
    "quantity",
    "invoice_date",
    "price",
    "customer_id",
    "country",
    "total_price",
    "transaction_type",
    "is_test_transaction",
    "customer_type",
]

TRANSACTION_TYPES = ("Regular", "Wholesale", "Bulk Corporate")
CUSTOMER_TYPES = ("Retail", "Wholesale")
