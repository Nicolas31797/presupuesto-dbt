-- El hecho no debe perder ni duplicar pesos respecto a la fuente limpia.
with fuente as (
    select fecha_corte, sum(apropiacion) a, sum(compromisos) c, sum(obligaciones) o, sum(pagos) p
    from {{ ref('stg_pgn__ejecucion') }} group by 1
),
hecho as (
    select fecha_corte, sum(apropiacion) a, sum(compromisos) c, sum(obligaciones) o, sum(pagos) p
    from {{ ref('fct_ejecucion_pgn') }} group by 1
)
select *
from fuente full outer join hecho using (fecha_corte)
where fuente.a is null or hecho.a is null
   or abs(fuente.a - hecho.a) > 1 or abs(fuente.c - hecho.c) > 1
   or abs(fuente.o - hecho.o) > 1 or abs(fuente.p - hecho.p) > 1
