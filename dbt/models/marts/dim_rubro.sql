-- Rubros del PGN (5 niveles, por entidad) y cuentas hoja de Casanare en una sola dimensión.
select
    rubro_key,
    'PGN'                         as origen,
    concat_ws('-', codigo_tipo_gasto, codigo_nivel_2, codigo_nivel_3, codigo_nivel_4,
              codigo_nivel_5)     as codigo_rubro,
    any_value(tipo_gasto)         as tipo_gasto,
    any_value(nombre_nivel_2)     as programa,
    any_value(nombre_nivel_4)     as nombre_rubro,
    any_value(nombre_nivel_5)     as detalle
from {{ ref('int_pgn__ejecucion_con_llaves') }}
group by all

union all

select
    md5('CASANARE|' || codigo_cuenta),
    'CASANARE',
    codigo_cuenta,
    any_value(tipo_gasto),
    null,
    any_value(nombre_cuenta),
    null
from {{ ref('int_casanare__flujos_mensuales') }}
group by codigo_cuenta
