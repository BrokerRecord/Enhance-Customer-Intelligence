-- Monthly sales trend: revenue, orders, active and new customers.
with sales as (

    select
        f.*,
        d.year_month
    from {{ ref('fct_sales') }} f
    join {{ ref('dim_date') }} d using (date_key)

),

first_month as (

    select customer_key, to_char(first_purchase_date, 'YYYY-MM') as year_month
    from {{ ref('dim_customer') }}

),

monthly as (

    select
        year_month,
        sum(line_amount)                    as revenue,
        count(distinct invoice_number)      as orders,
        count(distinct customer_key)        as active_customers,
        sum(quantity)                       as units_sold
    from sales
    group by year_month

),

new_customers as (

    select year_month, count(*) as new_customers
    from first_month
    group by year_month

)

select
    m.year_month,
    m.revenue,
    m.orders,
    m.active_customers,
    coalesce(n.new_customers, 0)                            as new_customers,
    m.units_sold,
    round(m.revenue / nullif(m.orders, 0), 2)               as avg_order_value,
    round(
        100.0 * (m.revenue - lag(m.revenue) over (order by m.year_month))
        / nullif(lag(m.revenue) over (order by m.year_month), 0), 2
    )                                                       as revenue_growth_pct
from monthly m
left join new_customers n using (year_month)
order by m.year_month
