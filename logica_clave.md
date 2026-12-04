# Lógica clave para estudiar

Lo que tienes que poder explicar sin ayuda en una entrevista: el modelo en estrella, dos
modelos dbt y un test. Cada sección trae el porqué, el código y las preguntas que te pueden
hacer.

---

## 0. El vocabulario presupuestal (lo primero que te preguntan)

El gasto público avanza en cuatro momentos, siempre en este orden:

| Momento | Qué significa | Ejemplo |
|---|---|---|
| **Apropiación** | Lo que la ley autoriza gastar en el año | 100 para una carretera |
| **Compromiso** | Se firmó un contrato que respalda ese dinero | Contrato de obra por 90 |
| **Obligación** | Se recibió la obra o el servicio y se debe pagar | Se entregó un tramo por 60 |
| **Pago** | Salió el dinero de la tesorería | Se pagaron 50 |

De ahí salen los indicadores (macro `dbt/macros/indicadores.sql`):

- **% comprometido** = compromisos / apropiación → 90 %.
- **% pagado** = pagos / apropiación → 50 %.
- **Reservas** = compromisos − obligaciones → 30: contratado pero aún no recibido.
- **Cuentas por pagar** = obligaciones − pagos → 10: recibido pero aún no pagado.
- **Rezago** = reservas + cuentas por pagar = compromisos − pagos → 40. Si el año cerrara
  hoy, eso pasaría a pesar sobre el presupuesto del año siguiente.

Hallazgo para contar: al 04/12/2026 el sector Transporte tiene 75 % comprometido pero solo
26 % pagado. Es el sector con más rezago: 8,8 billones, casi todo en reservas, es decir,
obras contratadas que aún no se han entregado.

---

## 1. El modelo en estrella

```
                     dim_fecha
                         │
   dim_sector ── dim_entidad ── fct_ejecucion_pgn ── dim_financiacion
                         │              │
                         │          dim_rubro
                         │              │
                         └── fct_ejecucion_mensual (Casanare)
```

**Hechos (lo que se mide):**

- `fct_ejecucion_pgn`: una fila por *fecha de corte × rubro × fuente de financiación*.
  Las medidas son apropiación, compromisos, obligaciones y pagos, acumulados en el año.
- `fct_ejecucion_mensual`: una fila por *mes × cuenta* de Casanare. Trae los acumulados y
  el movimiento del mes.

**Dimensiones (cómo se filtra y se agrupa):** fecha, entidad, sector, rubro, financiación.

**Las tres ideas que tienes que saber defender:**

1. **El grano.** Es lo primero que se define: qué representa una fila. Si no está claro,
   las sumas se duplican. El test `unique` sobre `ejecucion_key` lo vigila.
2. **Llaves sustitutas.** Las dimensiones se unen por un `md5(...)` de los códigos
   naturales, no por el nombre, porque los nombres cambian («GESTION GENERAL» vs.
   «GESTIÓN GENERAL»). El rubro del PGN incluye la entidad en su llave: el mismo código de
   rubro en dos entidades son dos líneas presupuestales distintas.
3. **Dimensiones conformadas.** Casanare (una gobernación) y el PGN (entidades nacionales)
   comparten `dim_entidad`, `dim_sector` y `dim_rubro`. Casanare entra como una entidad
   más con nivel «TERRITORIAL». Así un mismo tablero puede filtrar las dos fuentes.

**Por qué estrella y no una tabla plana:** los nombres viven una sola vez (en la
dimensión), los hechos son estrechos y rápidos de sumar, y cualquier herramienta de BI
(Power BI, Looker) entiende ese modelo directamente.

**Pregunta probable:** *¿Por qué dos tablas de hechos y no una?* Porque tienen grano
distinto: el PGN es una foto acumulada por día de corte, sin meses, y Casanare es una serie
mensual. Mezclarlas en una tabla obligaría a dejar columnas vacías y a sumar cosas que no
se pueden sumar entre sí.

---

## 2. Modelo dbt #1: `int_casanare__cuentas_hoja`

**Problema.** Casanare publica toda la jerarquía de cuentas: la cuenta `2.1` trae la suma
de `2.1.1` y `2.1.2`, y `2.1.1` a su vez la suma de sus hijas. Si sumas todas las filas,
cuentas el mismo peso varias veces. En 2021 la suma de todas las cuentas daba **8 veces**
el total real.

**Solución.** Quedarse solo con las **hojas**: las cuentas que no tienen ninguna hija en el
mismo periodo.

```sql
select padre.*
from cuentas as padre
where not exists (
    select 1
    from cuentas as hija
    where hija.periodo = padre.periodo
      and hija.codigo_cuenta like padre.codigo_cuenta || '.%'
)
```

Léelo así: «dame cada cuenta para la que **no existe** otra cuenta del mismo mes cuyo
código empiece por el suyo seguido de un punto». El `|| '.%'` importa: sin el punto, la
cuenta `2.1` tomaría a `2.10` como hija, y no lo es.

**Otras decisiones del modelo:**

- Excluye los años anteriores a `var('anio_minimo_casanare')` (2022). En 2021 Excel
  convirtió códigos como `2130500000000` en `2.1305E+13`, y la jerarquía se perdió.
- Si una hoja viene repetida en el mismo mes, la consolida con `group by` + `sum`.
- Clasifica el tipo de gasto según el catálogo CCPET: `2.1` es funcionamiento, `2.2`
  servicio de la deuda y `2.3` inversión.

**Cómo sé que está bien:** el test `hojas_sin_doble_conteo` compara la suma de las hojas
contra las filas de total que publica la propia fuente. Cuadra en 37 meses con menos de
0,1 % de diferencia.

---

## 3. Modelo dbt #2: `int_casanare__flujos_mensuales`

**Problema.** Casanare publica cifras **acumuladas** en el año. Para ver cuánto se pagó *en*
abril hay que restar el acumulado de marzo.

```sql
select
    *,
    pagos_acumulado - coalesce(lag(pagos_acumulado) over w, 0) as pagos_mes
from {{ ref('int_casanare__cuentas_hoja') }}
window w as (partition by anio, codigo_cuenta order by mes)
```

- `lag(x) over w` trae el valor de la fila anterior dentro de la misma ventana.
- `partition by anio, codigo_cuenta` define la ventana: cada cuenta en cada año es una
  serie aparte. **El año es clave**: sin él, enero de 2025 restaría diciembre de 2024 y
  daría un pago negativo enorme.
- `coalesce(..., 0)` maneja el primer mes, que no tiene mes anterior: el movimiento es el
  acumulado completo.

**Ejemplo real** (cuenta `B.4.0.121000.0.2.1.2.02.02.007.04`, seguros de cumplimiento, 2025):

| Mes | Pagos acumulados | Pagos del mes |
|---|---:|---:|
| Enero | 1.870.827 | 1.870.827 (no hay mes anterior) |
| Febrero | 1.870.827 | 0 |
| Marzo | 1.870.827 | 0 |
| Abril | 3.159.324 | 1.288.497 |

**Pregunta probable:** *¿Puede salir negativo?* Sí, y es correcto: pasa cuando la entidad
anula o corrige un pago de un mes anterior. Hay 12 casos. Por eso el test `no_negativo`
sobre `pagos_mes` está como advertencia (`warn`), no como error.

---

## 4. Un test: `ejecucion_ordenada`

Archivo: `dbt/tests/generic/ejecucion_ordenada.sql`. Es un **test genérico propio**: se
escribe una vez y se aplica a cualquier modelo desde el YAML.

```sql
{% test ejecucion_ordenada(model, apropiacion, compromisos, obligaciones, pagos, tolerancia=1) %}
select *
from {{ model }}
where {{ pagos }}        > {{ obligaciones }} + {{ tolerancia }}
   or {{ obligaciones }} > {{ compromisos }}  + {{ tolerancia }}
   or {{ compromisos }}  > {{ apropiacion }}  + {{ tolerancia }}
{% endtest %}
```

**Cómo funciona cualquier test de dbt:** es una consulta que busca filas **malas**. Si
devuelve cero filas, pasa; si devuelve alguna, falla (o avisa, según la `severity`).

**Qué vigila:** la regla de los cuatro momentos (sección 0): pagos ≤ obligaciones ≤
compromisos ≤ apropiación. No se puede pagar lo que no se ha recibido, ni contratar más de
lo autorizado. La `tolerancia` de 1 peso absorbe diferencias de redondeo.

**Cómo se usa** (`dbt/models/marts/_marts.yml`):

```yaml
- name: fct_ejecucion_pgn
  data_tests:
    - ejecucion_ordenada:
        arguments:
          apropiacion: apropiacion
          compromisos: compromisos
          obligaciones: obligaciones
          pagos: pagos
```

En Casanare se aplica igual, pero con `severity: warn`: la fuente trae 7 filas con pagos
mayores que las obligaciones. Es un error de registro de la entidad, no del pipeline, y se
documenta en lugar de esconderlo.

**Pregunta probable:** *¿Cómo sabes que tus tests sirven?* Rompiendo el código a
propósito. Al quitar `anio` del `partition by` del modelo #2, el test
`flujos_mensuales_cuadran_con_acumulado` falló con 305 filas. Al restaurarlo, volvió a
verde.

---

## 5. Preguntas rápidas para repasar

1. ¿Qué diferencia hay entre una reserva y una cuenta por pagar?
2. ¿Por qué la descarga es *idempotente* y qué significa? (Correrla dos veces no cambia
   nada: cada partición se guarda con un hash y, si no cambió, no se reescribe.)
3. ¿Por qué el PGN se guarda como una foto por fecha de corte? (La API solo da el
   acumulado a hoy; guardar fotos permite ver la evolución en el tiempo.)
4. ¿Qué hace la capa *staging* y qué no hace? (Limpia y tipa; no une tablas ni aplica
   reglas de negocio.)
5. ¿Qué corre el CI y por qué usa una muestra? (Lint, tipos, pytest y `dbt build`; la
   muestra está en el repo para que el CI no dependa de la API ni tarde minutos.)
