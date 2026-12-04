-- Desde 2023 Casanare publica filas de total ('.'). Lo apropiado en las cuentas hoja debe
-- igualar esos totales: si no, la detección de hojas cuenta de más o de menos.
-- Solo se comparan periodos con las dos filas de total (funcionamiento e inversión): 2022
-- no las trae, y 2023-01, 2024-02 y 2026-01 publicaron solo la de funcionamiento.
with totales as (
    select make_date(cast(_anio as int), cast(_mes as int), 1) as periodo, sum({{ a_numero('_apropiacion_definitiva_') }}) as total
    from {{ source('crudo', 'casanare') }}
    where trim(c_digo_cuenta_) = '.' and _anio >= 2023
    group by 1
    having count(*) >= 2
),
hojas as (
    select periodo, sum(apropiacion) as total
    from {{ ref('int_casanare__cuentas_hoja') }}
    group by periodo
)
select t.periodo, t.total as total_fuente, h.total as total_hojas
from totales t join hojas h using (periodo)
where abs(t.total - h.total) / nullif(t.total, 0) > 0.001
