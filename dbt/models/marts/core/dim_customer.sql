-- Customer dimension: one row per customer, with RFM segmentation attributes.
select
    customer_id                         as customer_key,
    customer_id,
    primary_country,
    customer_type,
    customer_segment,
    value_tier,
    r_score,
    f_score,
    m_score,
    rfm_score,
    rfm_total,
    recency_days,
    frequency                           as total_orders,
    monetary                            as total_spent,
    avg_order_value,
    units_purchased,
    first_purchase_at::date             as first_purchase_date,
    last_purchase_at::date              as last_purchase_date,
    tenure_days,
    round(tenure_days / 30.44, 1)       as tenure_months,
    snapshot_date
from {{ ref('int_customer_rfm') }}
