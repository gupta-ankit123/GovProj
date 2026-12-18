{#
  Use the configured +schema name as-is (silver / gold) instead of dbt's default
  of prefixing it with the target schema (e.g. "main_silver"). This gives us
  clean medallion schema names in DuckDB.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
