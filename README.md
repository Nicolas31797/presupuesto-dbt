# presupuesto-dbt

**English** · [Español](#español)

A tested data pipeline over Colombia's public budget execution: incremental download from
the open-data API, a dbt + DuckDB star schema, execution KPIs, CI on every push, and a
static report.

![Budget committed vs. paid, top 15 national entities](reporte/1-entidades.png)

## What it answers

- How much of each entity's and sector's budget is **committed, obligated and paid**?
- How large is the **budget lag** (committed but unpaid), and where is it?
- How does execution move **month by month** across years?

## Architecture

```
datos.gov.co (Socrata API)
   │  src/presupuesto   Python: incremental, idempotent download, retries, logging
   ▼
data/raw/*.jsonl        one file per partition + manifest with SHA-256
   │  dbt (dbt-duckdb)
   ▼
staging        clean and type: text figures → numbers, stray characters
intermediate   leaf accounts only, monthly flows from cumulative figures, surrogate keys
marts          star schema: 5 dimensions, 2 fact tables, 3 KPI marts
   │
   ▼
reporte/index.html (4 charts)   ·   docs/dbt-docs.html (lineage and definitions)
```

**Sources**

| Dataset | Publisher | Shape |
|---|---|---|
| `bpij-5vy9`: national budget (PGN) by budget line | Ministry of Finance | Year-to-date snapshot; stored once per cut-off date |
| `q4qw-wpp2`: monthly expenditure, Casanare | Casanare Governor's Office | Monthly cumulative series 2022–2026, figures as text |

**Star schema:** `fct_ejecucion_pgn` (cut-off date × budget line × funding source) and
`fct_ejecucion_mensual` (month × account), sharing conformed dimensions `dim_entidad`,
`dim_sector`, `dim_rubro`, `dim_fecha` and `dim_financiacion`. The KPIs (% committed,
% obligated, % paid, reserves, payables, lag) live in a single macro, so every mart uses
the same formula.

## How to run it

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups                         # install
uv run presupuesto descargar                 # download (run it again: nothing is rewritten)
cd dbt && uv run dbt build --profiles-dir .  # models + 48 data tests
cd .. && uv run python scripts/reporte.py    # report → reporte/index.html
cd dbt && uv run dbt docs generate --profiles-dir . --static   # docs
```

Tests and CI:

```bash
uv run pytest                 # 16 tests, 100% coverage (gate: 80%)
bash scripts/ci_local.sh      # same steps as .github/workflows/ci.yml
```

CI (`.github/workflows/ci.yml`) runs ruff, mypy `--strict`, pytest, and `dbt build` against
a small sample committed in `muestra/`, so it never depends on the live API.

## Design decisions

- **Idempotent, incremental download.** Each partition is written atomically (temp file +
  rename) and recorded with its hash. Unchanged partitions are skipped; for Casanare only
  missing months are fetched, plus the latest one, which the publisher may still revise.
- **National budget as dated snapshots.** The API only exposes year-to-date figures with no
  month column, so each run stores a dated snapshot and history builds up over time.
- **Leaf accounts only.** Casanare publishes every level of its account tree, which would
  count the same money several times. A `NOT EXISTS` query keeps accounts with no children.
  A test reconciles the leaves with the publisher's own totals: within 0.1% over 37 months.
- **2021 excluded: a source error.** The publisher's 2021 file has account codes mangled by
  Excel into scientific notation (`2.1305E+13`), which destroys the account tree: leaves can
  no longer be told apart from their parents, and summing them gives 8× the real total. The
  lost digits cannot be recovered reliably, so the year is left out (`anio_minimo_casanare`
  in `dbt_project.yml`) rather than published with wrong figures.
- **Source errors warn instead of failing the build.** Seven rows where payments exceed
  obligations, and twelve negative monthly payments (reversals), are flagged as `warn`.
  They are documented, not hidden.
- **Tests that catch bugs.** Removing `anio` from the window partition makes the flow
  reconciliation test fail on 305 rows.

## Findings (cut-off 2026-12-04)

- National budget (PGN): **COP 543.2 trillion** appropriated; **87.1%** committed,
  **78.3%** paid.
- Budget lag: **COP 47.9 trillion**. Transport carries the most, at COP 8.8 trillion: 75%
  committed but only 26% paid, nearly all of it in reserves (contracted, not yet delivered).
- The National Infrastructure Agency (ANI) has paid 12% of its budget with 70% committed;
  the disaster risk unit (UNGRD) has paid 24% with 99.9% committed.
- Casanare closed 2023 paying 86% of its budget and 2024 and 2025 at 82%. In each year
  payments jump in December.

Study notes in Spanish: [`logica_clave.md`](logica_clave.md).

---

## Español

Pipeline de datos con pruebas sobre la ejecución presupuestal pública de Colombia: descarga
incremental desde la API de datos abiertos, modelo en estrella con dbt y DuckDB,
indicadores de ejecución, CI en cada push y un reporte estático.

## Qué responde

- ¿Cuánto del presupuesto de cada entidad y sector está **comprometido, obligado y pagado**?
- ¿Cuánto es el **rezago** (comprometido sin pagar) y dónde se concentra?
- ¿Cómo avanza la ejecución **mes a mes** a lo largo de los años?

## Arquitectura

```
datos.gov.co (API Socrata)
   │  src/presupuesto   Python: descarga incremental e idempotente, reintentos, registro
   ▼
data/raw/*.jsonl        un archivo por partición + manifiesto con SHA-256
   │  dbt (dbt-duckdb)
   ▼
staging        limpia y tipa: cifras de texto → números, caracteres sueltos
intermediate   solo cuentas hoja, flujos mensuales desde acumulados, llaves sustitutas
marts          estrella: 5 dimensiones, 2 hechos, 3 marts de indicadores
   │
   ▼
reporte/index.html (4 gráficos)   ·   docs/dbt-docs.html (linaje y definiciones)
```

**Fuentes**

| Conjunto | Publica | Forma |
|---|---|---|
| `bpij-5vy9`: PGN por rubro | MinHacienda | Acumulado del año; se guarda una foto por fecha de corte |
| `q4qw-wpp2`: ejecución mensual de gastos | Gobernación de Casanare | Serie mensual acumulada 2022–2026, cifras como texto |

**Estrella:** `fct_ejecucion_pgn` (fecha de corte × rubro × fuente de financiación) y
`fct_ejecucion_mensual` (mes × cuenta), con las dimensiones conformadas `dim_entidad`,
`dim_sector`, `dim_rubro`, `dim_fecha` y `dim_financiacion`. Los indicadores (%
comprometido, % obligado, % pagado, reservas, cuentas por pagar, rezago) viven en una sola
macro, así que todos los marts usan la misma fórmula.

## Cómo correrlo

Requisitos: Python 3.11+ y [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups                         # instalar
uv run presupuesto descargar                 # descargar (correrlo otra vez no reescribe nada)
cd dbt && uv run dbt build --profiles-dir .  # modelos + 48 pruebas de datos
cd .. && uv run python scripts/reporte.py    # reporte → reporte/index.html
cd dbt && uv run dbt docs generate --profiles-dir . --static   # documentación
```

Pruebas y CI:

```bash
uv run pytest                 # 16 pruebas, 100 % de cobertura (mínimo exigido: 80 %)
bash scripts/ci_local.sh      # los mismos pasos de .github/workflows/ci.yml
```

El CI (`.github/workflows/ci.yml`) corre ruff, mypy `--strict`, pytest y `dbt build` sobre
una muestra pequeña versionada en `muestra/`, así que nunca depende de la API en vivo.

## Decisiones

- **Descarga incremental e idempotente.** Cada partición se escribe de forma atómica
  (temporal + renombrado) y queda registrada con su hash. Las que no cambian se omiten; de
  Casanare solo se piden los meses que faltan y el último, que la entidad aún puede corregir.
- **El PGN se guarda como fotos fechadas.** La API solo publica el acumulado a hoy, sin
  columna de mes. Cada corrida guarda una foto fechada y la historia se arma con el tiempo.
- **Solo cuentas hoja.** Casanare publica todos los niveles de su árbol de cuentas, lo que
  contaría la misma plata varias veces. Una consulta con `NOT EXISTS` deja solo las cuentas
  sin hijas. Una prueba concilia las hojas con los totales de la propia fuente: diferencia
  menor a 0,1 % en 37 meses.
- **2021 queda fuera por un error de la fuente.** El archivo 2021 que publica la
  Gobernación trae los códigos de cuenta dañados por Excel en notación científica
  (`2.1305E+13`). Eso rompe el árbol de cuentas: ya no se distinguen las hojas de sus padres
  y la suma da 8 veces el total real. Los dígitos perdidos no se pueden recuperar con
  certeza, así que el año se excluye (`anio_minimo_casanare` en `dbt_project.yml`) en vez de
  publicarlo con cifras falsas.
- **Los errores de la fuente avisan sin tumbar la construcción.** Siete filas con pagos
  mayores que las obligaciones y doce pagos mensuales negativos (anulaciones) van como
  `warn`. Quedan documentados, no escondidos.
- **Pruebas que detectan errores.** Al quitar `anio` de la partición de la ventana, la
  prueba de conciliación de flujos falla en 305 filas.

## Hallazgos (corte al 04/12/2026)

- PGN: **543,2 billones** de apropiación; **87,1 %** comprometido y **78,3 %** pagado.
- Rezago: **47,9 billones**. Transporte concentra el mayor, con 8,8 billones: 75 %
  comprometido pero solo 26 % pagado, casi todo en reservas (contratado y aún no entregado).
- La Agencia Nacional de Infraestructura (ANI) ha pagado 12 % de su presupuesto con 70 %
  comprometido; la UNGRD ha pagado 24 % con 99,9 % comprometido.
- Casanare cerró 2023 pagando 86 % de su presupuesto y 2024 y 2025 con 82 %. Cada año los
  pagos se disparan en diciembre.

Notas de estudio: [`logica_clave.md`](logica_clave.md).
