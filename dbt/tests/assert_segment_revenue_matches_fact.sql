-- Revenue per segment summed over all segments must equal total fact revenue.
with by_segment as (

    select sum(total_revenue) as revenue from {{ ref('mart_segment_kpis') }}

),

fact as (

    select sum(line_amount) as revenue from {{ ref('fct_sales') }}

)

select by_segment.revenue as segment_revenue, fact.revenue as fact_revenue
from by_segment cross join fact
where abs(by_segment.revenue - fact.revenue) > 1
