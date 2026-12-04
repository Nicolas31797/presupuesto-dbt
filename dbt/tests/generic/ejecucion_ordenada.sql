{#
  Regla presupuestal: no se paga lo que no se ha obligado, no se obliga lo que no se ha
  comprometido y no se compromete más de lo apropiado.
      pagos ≤ obligaciones ≤ compromisos ≤ apropiación
  `tolerancia` absorbe diferencias de redondeo en pesos. Devuelve las filas que violan la regla.
#}
{% test ejecucion_ordenada(model, apropiacion, compromisos, obligaciones, pagos, tolerancia=1) %}
select *
from {{ model }}
where {{ pagos }}        > {{ obligaciones }} + {{ tolerancia }}
   or {{ obligaciones }} > {{ compromisos }}  + {{ tolerancia }}
   or {{ compromisos }}  > {{ apropiacion }}  + {{ tolerancia }}
{% endtest %}
