-- Indicadores de ejecución por entidad nacional en cada fecha de corte.
with sumas as (
    select
        f.fecha_corte,
        f.entidad_key,
        sum(f.apropiacion)  as apropiacion,
        sum(f.compromisos)  as compromisos,
        sum(f.obligaciones) as obligaciones,
        sum(f.pagos)        as pagos
    from {{ ref('fct_ejecucion_pgn') }} as f
    group by all
)

select
    s.fecha_corte,
    e.codigo_entidad,
    e.nombre_entidad,
    sec.nombre_sector,
    s.apropiacion,
    s.compromisos,
    s.obligaciones,
    s.pagos,
    {{ indicadores_ejecucion() }}
from sumas as s
join {{ ref('dim_entidad') }} as e using (entidad_key)
join {{ ref('dim_sector') }}  as sec on sec.sector_key = e.sector_key
