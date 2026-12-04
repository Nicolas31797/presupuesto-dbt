-- La suma de los movimientos mensuales de un año debe dar el acumulado del último mes
-- publicado de ese año, por cuenta. Si falla, el cálculo con lag() está mal.
with por_cuenta as (
    select
        anio,
        codigo_cuenta,
        sum(pagos_mes)                         as suma_pagos_mes,
        arg_max(pagos_acumulado, mes)          as pagos_ultimo_mes,
        sum(compromisos_mes)                   as suma_compromisos_mes,
        arg_max(compromisos_acumulado, mes)    as compromisos_ultimo_mes
    from {{ ref('int_casanare__flujos_mensuales') }}
    group by anio, codigo_cuenta
)

select *
from por_cuenta
where abs(suma_pagos_mes - pagos_ultimo_mes) > 1
   or abs(suma_compromisos_mes - compromisos_ultimo_mes) > 1
