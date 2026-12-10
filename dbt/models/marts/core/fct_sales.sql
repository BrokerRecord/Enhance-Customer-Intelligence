-- Sales fact table. Grain: one row per invoice line.
-- Foreign keys point to dim_date, dim_customer, dim_product and dim_country.
select
    t.transaction_line_id                                   as sales_key,
    to_char(t.invoice_date, 'YYYYMMDD')::int                as date_key,
    t.customer_id                                           as customer_key,
    {{ surrogate_key(['t.stock_code']) }}                   as product_key,
    {{ surrogate_key(['t.country']) }}                      as country_key,
    -- degenerate dimension: the invoice has no attributes of its own
    t.invoice_number,
    t.invoiced_at,
    extract(hour from t.invoiced_at)::int                   as invoice_hour,
    t.transaction_type,
    t.is_test_transaction,
    -- measures
    t.quantity,
    t.unit_price,
    t.line_amount
from {{ ref('stg_transactions') }} t
