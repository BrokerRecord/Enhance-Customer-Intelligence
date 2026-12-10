-- Warns when a country appears in the data but not in seeds/country_regions.csv.
-- Fix: add the country to the seed.
{{ config(severity='warn') }}

select country
from {{ ref('dim_country') }}
where region = 'Unknown' and country <> 'Unspecified'
