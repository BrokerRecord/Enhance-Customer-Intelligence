-- The fact table must contain exactly the rows and revenue that were loaded.
-- Returns a row (= failure) if the counts or the totals differ.
with raw as (

    select count(*) as row_count, sum(total_price) as revenue
    from {{ source('raw', 'transactions_clean') }}

),

fct as (

    select count(*) as row_count, sum(line_amount) as revenue
    from {{ ref('fct_sales') }}

)

select raw.*, fct.row_count as fct_row_count, fct.revenue as fct_revenue
from raw cross join fct
where raw.row_count <> fct.row_count
   or abs(raw.revenue - fct.revenue) > 0.01
