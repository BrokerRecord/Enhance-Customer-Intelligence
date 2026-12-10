-- Product dimension: one row per stock code.
with lines as (

    select * from {{ ref('stg_transactions') }}

),

first_description as (

    -- The same stock code can have slightly different descriptions over time;
    -- keep the first one seen, as notebook 01 did.
    select distinct on (stock_code)
        stock_code,
        product_description
    from lines
    order by stock_code, transaction_line_id

),

sales_window as (

    select
        stock_code,
        min(invoice_date) as first_sold_date,
        max(invoice_date) as last_sold_date
    from lines
    group by stock_code

),

category_match as (

    -- Lowest priority number wins (Seasonal before Home Decor, etc.)
    select distinct on (d.stock_code)
        d.stock_code,
        k.product_category
    from first_description d
    join {{ ref('product_category_keywords') }} k
        on upper(d.product_description) like '%' || k.keyword || '%'
    order by d.stock_code, k.priority, k.keyword

)

select
    {{ surrogate_key(['d.stock_code']) }}                   as product_key,
    d.stock_code,
    d.product_description,
    coalesce(c.product_category, 'Other')                   as product_category,
    -- Postage, fees and manual adjustments are lines, not merchandise
    d.stock_code in (
        'POST', 'DOT', 'M', 'C2', 'D', 'S', 'B', 'PADS', 'CRUK',
        'BANK CHARGES', 'AMAZONFEE', 'ADJUST', 'ADJUST2', 'TEST001', 'TEST002'
    )                                                       as is_non_merchandise,
    w.first_sold_date,
    w.last_sold_date
from first_description d
join sales_window w using (stock_code)
left join category_match c using (stock_code)
