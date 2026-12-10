-- customer_type is a customer-level flag computed by the cleaning step:
-- every line of a customer must carry the same value.
select customer_id, count(distinct customer_type) as type_count
from {{ ref('stg_transactions') }}
group by customer_id
having count(distinct customer_type) > 1
