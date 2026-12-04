{# Usa el nombre de esquema tal cual (staging, intermediate, marts), sin prefijo del target. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}
