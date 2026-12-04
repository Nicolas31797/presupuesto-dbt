#!/usr/bin/env bash
# Reproduce en local los pasos de .github/workflows/ci.yml (sin act ni Docker).
set -euo pipefail
cd "$(dirname "$0")/.."
export DBT_PROFILES_DIR="$PWD/dbt"
export DBT_DUCKDB_PATH="$PWD/ci.duckdb"
rm -f "$DBT_DUCKDB_PATH"
paso() { echo; echo "==> $*"; }
paso "Instalar dependencias";        uv sync --all-groups --locked
paso "Lint (ruff)";                  uv run ruff check . && uv run ruff format --check .
paso "Tipos (mypy)";                 uv run mypy
paso "Pruebas de Python";            uv run pytest -q
paso "dbt build sobre la muestra";   (cd dbt && uv run dbt build --vars '{raw_dir: ../muestra}')
rm -f "$DBT_DUCKDB_PATH"
echo; echo "CI local: todo en verde"
