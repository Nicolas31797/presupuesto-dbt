-- Calendario diario que cubre todos los periodos y fechas de corte presentes.
with limites as (
    select
        least(
            (select min(periodo) from {{ ref('int_casanare__flujos_mensuales') }}),
            (select min(fecha_corte) from {{ ref('stg_pgn__ejecucion') }})
        ) as desde,
        greatest(
            (select max(periodo) from {{ ref('int_casanare__flujos_mensuales') }}),
            (select max(fecha_corte) from {{ ref('stg_pgn__ejecucion') }})
        ) as hasta
),

dias as (
    select cast(unnest(generate_series(
        date_trunc('year', desde), date_trunc('year', hasta) + interval 1 year - interval 1 day,
        interval 1 day
    )) as date) as fecha
    from limites
)

select
    fecha,
    year(fecha)                       as anio,
    month(fecha)                      as mes,
    quarter(fecha)                    as trimestre,
    cast(date_trunc('month', fecha) as date) as primer_dia_mes,
    strftime(fecha, '%Y-%m')          as anio_mes,
    ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre',
     'Octubre','Noviembre','Diciembre'][month(fecha)] as nombre_mes
from dias
