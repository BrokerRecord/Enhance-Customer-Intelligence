{#
    Generic test: cancelled invoices start with "C" and must have been removed by the
    cleaning step. Any row returned is a failure.
#}
{% test not_cancelled_invoice(model, column_name) %}

select {{ column_name }}
from {{ model }}
where {{ column_name }} like 'C%'

{% endtest %}
