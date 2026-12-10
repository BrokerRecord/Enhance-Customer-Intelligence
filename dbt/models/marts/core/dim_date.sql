-- Date dimension: one row per calendar day between the first and last invoice,
-- including days without sales (so time series in Power BI have no gaps).
with bounds as (

    select min(invoice_date) as start_date, max(invoice_date) as end_date
    from {{ ref('stg_transactions') }}

),

days as (

    select generate_series(start_date, end_date, interval '1 day')::date as date_day
    from bounds

)

select
    to_char(date_day, 'YYYYMMDD')::int                      as date_key,
    date_day                                                as full_date,
    extract(year from date_day)::int                        as year,
    extract(quarter from date_day)::int                     as quarter,
    extract(month from date_day)::int                       as month,
    trim(to_char(date_day, 'Month'))                        as month_name,
    extract(day from date_day)::int                         as day_of_month,
    extract(isodow from date_day)::int                      as day_of_week,
    trim(to_char(date_day, 'Day'))                          as day_name,
    extract(week from date_day)::int                        as week_of_year,
    extract(isodow from date_day) in (6, 7)                 as is_weekend,
    to_char(date_day, 'YYYY-MM')                            as year_month,
    extract(year from date_day)::int || '-Q'
        || extract(quarter from date_day)::int              as year_quarter
from days
