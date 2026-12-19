{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set allowed_schemas = ['STAGING', 'INTERMEDIATE', 'MARTS'] -%}
    {%- if custom_schema_name is none or custom_schema_name | trim == '' -%}
        {{ target.schema | trim | upper }}
    {%- else -%}
        {%- set candidate = custom_schema_name | trim | upper -%}
        {%- if candidate in allowed_schemas -%}
            {{ candidate }}
        {%- else -%}
            {{ target.schema | trim | upper }}
        {%- endif -%}
    {%- endif -%}
{%- endmacro %}
