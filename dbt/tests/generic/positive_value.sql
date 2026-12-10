{#
    Generic test: fails for every row where the column is zero, negative or null.
    Use it in YAML like a built-in test:   data_tests: [positive_value]
#}
{% test positive_value(model, column_name) %}

select {{ column_name }}
from {{ model }}
where {{ column_name }} is null or {{ column_name }} <= 0

{% endtest %}
