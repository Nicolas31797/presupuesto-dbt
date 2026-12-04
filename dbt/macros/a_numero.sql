{#- Convierte las cifras de Casanare ('1,234.50', '- 0', '-1,000') en DOUBLE. -#}
{% macro a_numero(columna) -%}
    coalesce(try_cast(replace(replace(trim({{ columna }}), ',', ''), '- ', '-') as double), 0)
{%- endmacro %}
