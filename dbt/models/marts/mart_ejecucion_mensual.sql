-- Ejecución mes a mes de Casanare, total y por tipo de gasto: acumulado del año,
-- movimiento del mes y avance contra la apropiación vigente de ese mes.
with sumas as (
    select
        f.periodo,
        r.tipo_gasto,
        sum(f.apropiacion)            as apropiacion,
        sum(f.compromisos_acumulado)  as compromisos,
        sum(f.obligaciones_acumulado) as obligaciones,
        sum(f.pagos_acumulado)        as pagos,
        sum(f.compromisos_mes)        as compromisos_mes,
        sum(f.obligaciones_mes)       as obligaciones_mes,
        sum(f.pagos_mes)              as pagos_mes
    from {{ ref('fct_ejecucion_mensual') }} as f
    join {{ ref('dim_rubro') }} as r using (rubro_key)
    group by grouping sets ((f.periodo, r.tipo_gasto), (f.periodo))
)

select
    s.periodo,
    d.anio,
    d.mes,
    d.nombre_mes,
    coalesce(s.tipo_gasto, 'TOTAL') as tipo_gasto,
    s.apropiacion,
    s.compromisos,
    s.obligaciones,
    s.pagos,
    s.compromisos_mes,
    s.obligaciones_mes,
    s.pagos_mes,
    {{ indicadores_ejecucion() }}
from sumas as s
join {{ ref('dim_fecha') }} as d on d.fecha = s.periodo
