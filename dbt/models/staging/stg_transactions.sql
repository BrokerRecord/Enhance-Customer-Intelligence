-- Staging: one row per invoice line, renamed and typed. No business logic here,
-- only what every downstream model would otherwise repeat.
with source as (

    select * from {{ source('raw', 'transactions_clean') }}

)

select
    source_row_id                               as transaction_line_id,
    invoice                                     as invoice_number,
    stockcode                                   as stock_code,
    trim(description)                           as product_description,
    customer_id,
    trim(country)                               as country,
    invoice_date                                as invoiced_at,
    invoice_date::date                          as invoice_date,
    quantity,
    price::numeric(12, 3)                       as unit_price,
    total_price::numeric(14, 3)                 as line_amount,
    transaction_type,
    is_test_transaction,
    customer_type,
    source_sheet,
    _loaded_at                                  as loaded_at
from source
