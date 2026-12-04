{#- Indicadores de ejecución a partir de sumas de apropiación, compromisos, obligaciones y pagos.
    Se usa en todos los marts para que la fórmula sea una sola. -#}
{% macro indicadores_ejecucion(apropiacion='apropiacion', compromisos='compromisos',
                                obligaciones='obligaciones', pagos='pagos') -%}
    round({{ compromisos }} / nullif({{ apropiacion }}, 0), 4)   as pct_comprometido,
    round({{ obligaciones }} / nullif({{ apropiacion }}, 0), 4)  as pct_obligado,
    round({{ pagos }} / nullif({{ apropiacion }}, 0), 4)         as pct_pagado,
    {{ compromisos }} - {{ obligaciones }}                       as reservas,
    {{ obligaciones }} - {{ pagos }}                             as cuentas_por_pagar,
    {{ compromisos }} - {{ pagos }}                              as rezago,
    round(({{ compromisos }} - {{ pagos }}) / nullif({{ compromisos }}, 0), 4) as pct_rezago
{%- endmacro %}
