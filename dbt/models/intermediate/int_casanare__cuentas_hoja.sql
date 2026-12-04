-- Casanare publica la jerarquía completa: la cuenta '2.1' trae la suma de '2.1.1', '2.1.2'…
-- Sumar todo contaría varias veces lo mismo. Aquí se dejan solo las hojas: cuentas sin
-- ninguna cuenta hija en el mismo periodo. También se descartan años con códigos dañados
-- por Excel (notación científica como '2.1305E+13'), que rompen la jerarquía.
with cuentas as (
    select *
    from {{ ref('stg_casanare__ejecucion_mensual') }}
    where anio >= {{ var('anio_minimo_casanare') }}
      and codigo_cuenta not ilike '%E+%'
),

hojas as (
    select padre.*
    from cuentas as padre
    where not exists (
        select 1
        from cuentas as hija
        where hija.periodo = padre.periodo
          and hija.codigo_cuenta like padre.codigo_cuenta || '.%'
    )
),

-- Una misma cuenta hoja puede venir repetida en un periodo (filas partidas por la entidad):
-- se consolida en una fila.
consolidado as (
    select
        anio, mes, periodo, codigo_cuenta,
        any_value(nombre_cuenta)        as nombre_cuenta,
        sum(apropiacion_inicial)        as apropiacion_inicial,
        sum(apropiacion)                as apropiacion,
        sum(cdp_acumulado)              as cdp_acumulado,
        sum(compromisos_acumulado)      as compromisos_acumulado,
        sum(obligaciones_acumulado)     as obligaciones_acumulado,
        sum(pagos_acumulado)            as pagos_acumulado
    from hojas
    group by anio, mes, periodo, codigo_cuenta
)

select
    *,
    -- Clasificador CCPET: 2.1 funcionamiento, 2.2 deuda, 2.3 inversión.
    case
        when regexp_matches(codigo_cuenta, '(^|\.)2\.3(\.|$)') then 'INVERSION'
        when regexp_matches(codigo_cuenta, '(^|\.)2\.2(\.|$)') then 'SERVICIO DE LA DEUDA PÚBLICA'
        when regexp_matches(codigo_cuenta, '(^|\.)2\.1(\.|$)') then 'FUNCIONAMIENTO'
        else 'SIN CLASIFICAR'
    end as tipo_gasto
from consolidado
