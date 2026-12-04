-- Indicadores de ejecución por sector y tipo de gasto en cada fecha de corte.
with sumas as (
    select
        f.fecha_corte,
        f.sector_key,
        r.tipo_gasto,
        sum(f.apropiacion)  as apropiacion,
        sum(f.compromisos)  as compromisos,
        sum(f.obligaciones) as obligaciones,
        sum(f.pagos)        as pagos
    from {{ ref('fct_ejecucion_pgn') }} as f
    join {{ ref('dim_rubro') }} as r using (rubro_key)
    group by grouping sets ((f.fecha_corte, f.sector_key, r.tipo_gasto),
                            (f.fecha_corte, f.sector_key))
)

select
    s.fecha_corte,
    sec.codigo_sector,
    sec.nombre_sector,
    coalesce(s.tipo_gasto, 'TOTAL') as tipo_gasto,
    s.apropiacion,
    s.compromisos,
    s.obligaciones,
    s.pagos,
    {{ indicadores_ejecucion() }}
from sumas as s
join {{ ref('dim_sector') }} as sec using (sector_key)
