"""Genera `muestra/`: un recorte pequeño y estable de `data/raw/` para el CI.

- PGN: todas las filas de 3 sectores de la última fecha de corte.
- Casanare: 2024 y 2025 completos, 40 cuentas hoja fijas (sin filas de total).

Uso: uv run python scripts/crear_muestra.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "data" / "raw"
MUESTRA = RAIZ / "muestra"
SECTORES = {"EDUCACION", "AMBIENTE Y DESARROLLO SOSTENIBLE", "CULTURA"}
ANIOS = {2024, 2025}
CUENTAS = 40


def leer(ruta: Path) -> list[dict[str, object]]:
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea]


def escribir(ruta: Path, filas: list[dict[str, object]]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    texto = "".join(json.dumps(f, ensure_ascii=False, sort_keys=True) + "\n" for f in filas)
    ruta.write_text(texto, encoding="utf-8")


def main() -> None:
    if MUESTRA.exists():
        shutil.rmtree(MUESTRA)

    corte = sorted((CRUDO / "pgn").glob("*.jsonl"))[-1]
    pgn = [f for f in leer(corte) if str(f.get("nombresector", "")).strip() in SECTORES]
    escribir(MUESTRA / "pgn" / corte.name, pgn)

    archivos = sorted((CRUDO / "casanare").glob("*.jsonl"))
    archivos = [a for a in archivos if int(a.stem.split("=")[1][:4]) in ANIOS]
    total = 0
    for anio in sorted(ANIOS):
        por_archivo = {a: leer(a) for a in archivos if a.stem.split("=")[1].startswith(str(anio))}
        # Casanare recodifica sus cuentas cada año: se eligen las presentes en todos los
        # meses de ese año, para que la serie mensual sea continua.
        comunes = set.intersection(
            *(
                {str(f.get("c_digo_cuenta_", "")).strip() for f in filas}
                for filas in por_archivo.values()
            )
        )
        codigos = sorted(c for c in comunes if c not in {"", "."} and "E+" not in c)
        hojas = [c for c in codigos if not any(o.startswith(c + ".") for o in codigos)]
        cuota = CUENTAS // len(ANIOS)
        elegidas = set(hojas[:: max(1, len(hojas) // cuota)][:cuota])
        for archivo, filas in por_archivo.items():
            sel = [f for f in filas if str(f.get("c_digo_cuenta_", "")).strip() in elegidas]
            escribir(MUESTRA / "casanare" / archivo.name, sel)
            total += len(sel)
    print(f"muestra: pgn {len(pgn)} filas, casanare {total} filas en {len(archivos)} periodos")


if __name__ == "__main__":
    main()
