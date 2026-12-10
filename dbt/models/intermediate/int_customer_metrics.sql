-- One row per customer: purchase history aggregates used by RFM and dim_customer.
with lines as (

    select * from {{ ref('stg_transactions') }}

),

snapshot as (

    -- "Today" for recency = the day after the last invoice in the data
    select max(invoice_date) + 1 as snapshot_date from lines

),

country_ranked as (

    -- A few customers order from several countries: keep the most frequent one
    select
        customer_id,
        country,
        row_number() over (
            partition by customer_id order by count(*) desc, country
        ) as country_rank
    from lines
    group by customer_id, country

),

aggregated as (

    select
        customer_id,
        min(invoiced_at)                as first_purchase_at,
        max(invoiced_at)                as last_purchase_at,
        count(distinct invoice_number)  as frequency,
        sum(line_amount)                as monetary,
        count(*)                        as line_count,
        sum(quantity)                   as units_purchased,
        -- identical on every line of a customer (set by the cleaning step)
        max(customer_type)              as customer_type
    from lines
    group by customer_id

)

select
    a.customer_id,
    c.country                                               as primary_country,
    a.customer_type,
    a.first_purchase_at,
    a.last_purchase_at,
    s.snapshot_date,
    s.snapshot_date - a.last_purchase_at::date              as recency_days,
    a.frequency,
    a.monetary::numeric(14, 2)                              as monetary,
    a.line_count,
    a.units_purchased,
    s.snapshot_date - a.first_purchase_at::date             as tenure_days,
    round((a.monetary / a.frequency)::numeric, 2)           as avg_order_value
from aggregated a
cross join snapshot s
left join country_ranked c
    on c.customer_id = a.customer_id and c.country_rank = 1
