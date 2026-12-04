-- Hecho: ejecución mensual de Casanare.
-- Grano: periodo (primer día del mes) × cuenta hoja. Trae acumulados y movimiento del mes.
select
    md5(periodo || '|' || codigo_cuenta)  as ejecucion_mensual_key,
    periodo,
    md5('CASANARE|GOBERNACION')           as entidad_key,
    md5('TERRITORIAL')                    as sector_key,
    md5('CASANARE|' || codigo_cuenta)     as rubro_key,
    apropiacion,
    compromisos_acumulado,
    obligaciones_acumulado,
    pagos_acumulado,
    compromisos_mes,
    obligaciones_mes,
    pagos_mes
from {{ ref('int_casanare__flujos_mensuales') }}
