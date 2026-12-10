{#
    By default dbt prefixes custom schemas with the target schema ("analytics_marts").
    This override uses the custom schema name as-is ("marts"), which reads better in
    Power BI and DBeaver. Models without a custom schema go to the target schema.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
