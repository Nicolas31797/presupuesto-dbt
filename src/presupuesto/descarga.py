"""Descarga incremental e idempotente de las dos fuentes.

- PGN: la API publica la ejecución acumulada a hoy. Cada corrida guarda la foto del día
  (`corte=AAAA-MM-DD`); si ya existe, no se vuelve a pedir. Con fotos de varios días el
  pipeline arma la evolución en el tiempo.
- Casanare: la API publica un histórico mensual. Se piden solo los periodos que faltan,
  más el último, que la entidad aún puede corregir.

Correr dos veces seguidas no cambia nada: las particiones con el mismo contenido se dejan
como están (mismo hash) y el manifiesto no se toca.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from typing import Any

from .almacen import Almacen, Estado
from .cliente import ClienteSocrata, Fila
from .fuentes import CASANARE, PGN, numero_mes

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Resultado:
    fuente: str
    clave: str
    estado: Estado
    filas: int


def _con_metadatos(filas: Iterator[Fila], **extra: Any) -> Iterator[Fila]:
    for fila in filas:
        yield {**fila, **{f"_{k}": v for k, v in extra.items()}}


def descargar_pgn(
    cliente: ClienteSocrata, almacen: Almacen, hoy: date, forzar: bool = False
) -> list[Resultado]:
    clave = f"corte={hoy.isoformat()}"
    if almacen.existe(PGN.nombre, clave) and not forzar:
        log.info("pgn %s ya descargado; se omite", clave)
        return [Resultado(PGN.nombre, clave, "omitido", 0)]
    filas = _con_metadatos(cliente.paginar(PGN.dataset), fecha_corte=hoy.isoformat())
    particion, estado = almacen.escribir(PGN.nombre, clave, filas)
    log.info("pgn %s: %s (%d filas)", clave, estado, particion.filas)
    return [Resultado(PGN.nombre, clave, estado, particion.filas)]


def periodos_casanare(cliente: ClienteSocrata) -> dict[tuple[int, int], list[str]]:
    """Periodos publicados: (año, mes) -> grafías del mes tal como vienen ('Junio', 'junio')."""
    filas = cliente.consultar(
        CASANARE.dataset,
        {"$select": "_a_o, mes", "$group": "_a_o, mes", "$limit": "5000"},
    )
    periodos: dict[tuple[int, int], list[str]] = {}
    for fila in filas:
        if not fila.get("_a_o") or not fila.get("mes"):
            continue
        periodo = (int(fila["_a_o"]), numero_mes(fila["mes"]))
        periodos.setdefault(periodo, []).append(fila["mes"])
    return periodos


def descargar_casanare(
    cliente: ClienteSocrata,
    almacen: Almacen,
    forzar: bool = False,
    desde_anio: int | None = None,
) -> list[Resultado]:
    periodos = periodos_casanare(cliente)
    if desde_anio is not None:
        periodos = {p: m for p, m in periodos.items() if p[0] >= desde_anio}
    if not periodos:
        log.warning("casanare: la API no devolvió periodos")
        return []
    ultimo = max(periodos)
    resultados: list[Resultado] = []
    for (anio, mes), grafias in sorted(periodos.items()):
        clave = f"periodo={anio}-{mes:02d}"
        if almacen.existe(CASANARE.nombre, clave) and not forzar and (anio, mes) != ultimo:
            resultados.append(Resultado(CASANARE.nombre, clave, "omitido", 0))
            continue
        lista = ", ".join(f"'{g}'" for g in grafias)
        filas = _con_metadatos(
            cliente.paginar(CASANARE.dataset, {"$where": f"_a_o='{anio}' AND mes in({lista})"}),
            anio=anio,
            mes=mes,
        )
        particion, estado = almacen.escribir(CASANARE.nombre, clave, filas)
        log.info("casanare %s: %s (%d filas)", clave, estado, particion.filas)
        resultados.append(Resultado(CASANARE.nombre, clave, estado, particion.filas))
    omitidos = sum(r.estado == "omitido" for r in resultados)
    if omitidos:
        log.info("casanare: %d periodos ya descargados se omitieron", omitidos)
    return resultados
