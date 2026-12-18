{#
  Reusable cleaning macros for the silver layer. Government sources are messy;
  these centralise the fixes so every staging model cleans the same way.
#}

{# Canonical financial year "YYYY-YY": collapses "2019-2020" -> "2019-20". #}
{% macro canonical_fy(col) -%}
    regexp_replace(trim({{ col }}), '^([0-9]{4})-[0-9]{2}([0-9]{2})$', '\1-\2')
{%- endmacro %}

{# Join key for a ministry: trim, collapse whitespace, upper-case, and drop a
   leading "MINISTRY OF " so "Defence" and "Ministry of Defence" unify. #}
{% macro ministry_key(col) -%}
    regexp_replace(
        upper(regexp_replace(trim({{ col }}), '\s+', ' ', 'g')),
        '^MINISTRY OF ', ''
    )
{%- endmacro %}

{# Parse an amount given in ₹ crore as a possibly comma-grouped string.
   Blank / NULL -> NULL. "4,71,378" -> 471378. #}
{% macro parse_cr(col) -%}
    try_cast(replace(nullif(trim({{ col }}), ''), ',', '') as bigint)
{%- endmacro %}
