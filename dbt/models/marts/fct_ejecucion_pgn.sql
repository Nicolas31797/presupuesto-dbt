-- Hecho: ejecución acumulada del PGN.
-- Grano: fecha de corte × entidad × rubro × fuente de financiación.
select
    md5(concat_ws('|', fecha_corte, rubro_key, financiacion_key)) as ejecucion_key,
    fecha_corte,
    entidad_key,
    sector_key,
    rubro_key,
    financiacion_key,
    sum(apropiacion)  as apropiacion,
    sum(compromisos)  as compromisos,
    sum(obligaciones) as obligaciones,
    sum(pagos)        as pagos
from {{ ref('int_pgn__ejecucion_con_llaves') }}
group by all
