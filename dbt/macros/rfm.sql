{#
    RFM segment rules from notebook 02 (segment_customers). Rules are checked in order and
    the first match wins, so the order of the WHEN branches matters.
#}
{% macro rfm_segment(r, f, m) -%}
    case
        when {{ r }} >= 3 and {{ f }} >= 3 and {{ m }} >= 3 then 'Champions'
        when {{ r }} >= 2 and {{ f }} >= 3 and {{ m }} >= 3 then 'Loyal Customers'
        when {{ r }} >= 3 and {{ f }} >= 2 and {{ m }} = 2  then 'Potential Loyalists'
        when {{ r }} >= 3 and {{ f }} = 1                   then 'New Customers'
        when {{ r }} >= 3 and {{ f }} = 2 and {{ m }} = 1   then 'Promising'
        when {{ r }} = 2  and {{ f }} <= 2 and {{ m }} <= 2 then 'Need Attention'
        when {{ r }} = 2  and {{ f }} <= 1                  then 'About to Sleep'
        when {{ r }} = 1  and {{ f }} >= 2                  then 'At Risk'
        when {{ r }} = 1  and {{ f }} = 1 and {{ m }} = 1   then 'Hibernating'
        when {{ r }} = 1  and {{ f }} = 1 and {{ m }} <= 2  then 'Lost'
        else 'Other'
    end
{%- endmacro %}

{#
    Value tier by total spend. Bounds come from the `value_tier_bounds` project variable.
#}
{% macro value_tier(amount) -%}
    {%- set b = var('value_tier_bounds') -%}
    case
        when {{ amount }} < {{ b[0] }} then 'Bronze'
        when {{ amount }} < {{ b[1] }} then 'Silver'
        when {{ amount }} < {{ b[2] }} then 'Gold'
        when {{ amount }} < {{ b[3] }} then 'Platinum'
        else 'Diamond'
    end
{%- endmacro %}

{# md5 surrogate key from one or more columns: stable across full reloads. #}
{% macro surrogate_key(columns) -%}
    md5(concat_ws('||', {% for c in columns %}coalesce(cast({{ c }} as text), '_null_'){% if not loop.last %}, {% endif %}{% endfor %}))
{%- endmacro %}
