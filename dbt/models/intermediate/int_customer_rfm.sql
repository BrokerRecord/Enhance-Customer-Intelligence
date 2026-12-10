-- RFM scores (1 = worst, 4 = best) and segments, as in notebook 02.
--   pandas qcut(q=4) ~ SQL ntile(4); customer_id breaks ties so results are repeatable.
--   Recency: fewer days since the last purchase is better, hence "order by ... desc".
with metrics as (

    select * from {{ ref('int_customer_metrics') }}

),

scored as (

    select
        *,
        ntile(4) over (order by recency_days desc, customer_id) as r_score,
        ntile(4) over (order by frequency, customer_id)         as f_score,
        ntile(4) over (order by monetary, customer_id)          as m_score
    from metrics

)

select
    *,
    concat(r_score, f_score, m_score)               as rfm_score,
    r_score + f_score + m_score                     as rfm_total,
    {{ rfm_segment('r_score', 'f_score', 'm_score') }} as customer_segment,
    {{ value_tier('monetary') }}                    as value_tier
from scored
