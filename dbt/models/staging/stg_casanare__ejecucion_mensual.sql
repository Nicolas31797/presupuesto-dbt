-- Una fila por periodo × cuenta, con cifras acumuladas del año hasta ese mes.
-- Quita filas sin código y los totales '.', que repiten la suma de las cuentas.
with origen as (
    select * from {{ source('crudo', 'casanare') }}
)

select
    cast(_anio as integer)                                     as anio,
    cast(_mes as integer)                                      as mes,
    make_date(cast(_anio as integer), cast(_mes as integer), 1) as periodo,
    trim(c_digo_cuenta_)                                       as codigo_cuenta,
    trim(regexp_replace(nombre_cuenta_, '\s+', ' ', 'g'))      as nombre_cuenta,
    {{ a_numero('_apropiacion_inicial_') }}                    as apropiacion_inicial,
    {{ a_numero('_apropiacion_definitiva_') }}                 as apropiacion,
    {{ a_numero('_tramite_certificados_acumulado_') }}         as cdp_acumulado,
    {{ a_numero('_tramite_compromisos_acumulado_') }}          as compromisos_acumulado,
    {{ a_numero('_tramite_obligaciones_acumulado_') }}         as obligaciones_acumulado,
    {{ a_numero('_tramite_pagos_acumulado_') }}                as pagos_acumulado
from origen
where c_digo_cuenta_ is not null
  and trim(c_digo_cuenta_) not in ('', '.')
