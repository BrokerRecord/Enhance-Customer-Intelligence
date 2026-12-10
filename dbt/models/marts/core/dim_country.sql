-- Country dimension with sales region (from the country_regions seed).
with countries as (

    select distinct country from {{ ref('stg_transactions') }}

)

select
    {{ surrogate_key(['c.country']) }}      as country_key,
    c.country,
    coalesce(r.region, 'Unknown')           as region,
    c.country = 'United Kingdom'            as is_domestic
from countries c
left join {{ ref('country_regions') }} r using (country)
