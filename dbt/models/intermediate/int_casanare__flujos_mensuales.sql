-- Las cifras de Casanare son acumuladas en el año. El movimiento de cada mes es el
-- acumulado del mes menos el del mes anterior publicado (de la misma cuenta y año).
-- Si la cuenta aparece por primera vez en el año, el flujo es el acumulado completo.
select
    *,
    compromisos_acumulado  - coalesce(lag(compromisos_acumulado)  over w, 0) as compromisos_mes,
    obligaciones_acumulado - coalesce(lag(obligaciones_acumulado) over w, 0) as obligaciones_mes,
    pagos_acumulado        - coalesce(lag(pagos_acumulado)        over w, 0) as pagos_mes
from {{ ref('int_casanare__cuentas_hoja') }}
window w as (partition by anio, codigo_cuenta order by mes)
