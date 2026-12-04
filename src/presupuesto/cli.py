"""Línea de comandos: `presupuesto descargar`."""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from .almacen import Almacen
from .cliente import ClienteSocrata, ErrorDescarga
from .descarga import Resultado, descargar_casanare, descargar_pgn


def configurar_registro(carpeta_logs: Path, verboso: bool = False) -> None:
    carpeta_logs.mkdir(parents=True, exist_ok=True)
    formato = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    logging.basicConfig(
        level=logging.DEBUG if verboso else logging.INFO,
        format=formato,
        handlers=[
            logging.StreamHandler(sys.stderr),
            logging.FileHandler(carpeta_logs / "descarga.log", encoding="utf-8"),
        ],
        force=True,
    )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="presupuesto")
    sub = parser.add_subparsers(dest="comando", required=True)
    d = sub.add_parser("descargar", help="Descarga incremental desde datos.gov.co")
    d.add_argument("--fuente", choices=["pgn", "casanare", "todas"], default="todas")
    d.add_argument("--destino", type=Path, default=Path("data/raw"))
    d.add_argument("--forzar", action="store_true", help="Vuelve a pedir todo")
    d.add_argument("--desde-anio", type=int, default=None, help="Solo Casanare")
    d.add_argument("--fecha-corte", type=date.fromisoformat, default=None, help="Solo PGN")
    d.add_argument("--logs", type=Path, default=Path("logs"))
    d.add_argument("-v", "--verboso", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None, cliente: ClienteSocrata | None = None) -> int:
    args = construir_parser().parse_args(argv)
    configurar_registro(args.logs, args.verboso)
    log = logging.getLogger("presupuesto")
    cliente = cliente or ClienteSocrata()
    almacen = Almacen(args.destino)
    resultados: list[Resultado] = []
    try:
        if args.fuente in ("pgn", "todas"):
            corte = args.fecha_corte or date.today()
            resultados += descargar_pgn(cliente, almacen, corte, args.forzar)
        if args.fuente in ("casanare", "todas"):
            resultados += descargar_casanare(cliente, almacen, args.forzar, args.desde_anio)
    except ErrorDescarga as exc:
        log.error("Descarga fallida: %s", exc)
        return 1
    conteo = Counter(r.estado for r in resultados)
    filas = sum(r.filas for r in resultados)
    resumen = ", ".join(f"{k}={v}" for k, v in sorted(conteo.items()))
    log.info("Resumen: %s; %d filas procesadas", resumen, filas)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
