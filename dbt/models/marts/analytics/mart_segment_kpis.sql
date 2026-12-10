-- KPIs per RFM segment (replaces the segment_kpis table built in notebook 02).
with customers as (

    select * from {{ ref('dim_customer') }}

)

select
    customer_segment,
    count(*)                                                    as customer_count,
    round(avg(recency_days), 2)                                 as avg_recency_days,
    round(avg(total_orders), 2)                                 as avg_frequency,
    round(avg(total_spent), 2)                                  as avg_monetary,
    sum(total_spent)                                            as total_revenue,
    round(100.0 * count(*) / sum(count(*)) over (), 2)          as customer_pct,
    round(100.0 * sum(total_spent) / sum(sum(total_spent)) over (), 2) as revenue_pct
from customers
group by customer_segment
