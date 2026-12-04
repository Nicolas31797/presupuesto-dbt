"""Almacén de particiones crudas en NDJSON, con escritura atómica y manifiesto."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

Estado = Literal["nuevo", "actualizado", "sin_cambios", "omitido"]


@dataclass(frozen=True)
class Particion:
    fuente: str
    clave: str
    filas: int
    sha256: str
    descargado_en: str


class Almacen:
    """Guarda cada partición en `<raiz>/<fuente>/<clave>.jsonl`.

    La escritura va a un temporal y se renombra al final: una descarga interrumpida nunca
    deja un archivo a medias. El manifiesto registra filas y hash de cada partición.
    """

    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz
        self.ruta_manifiesto = raiz / "manifiesto.json"

    def ruta(self, fuente: str, clave: str) -> Path:
        return self.raiz / fuente / f"{clave}.jsonl"

    def existe(self, fuente: str, clave: str) -> bool:
        return self.ruta(fuente, clave).exists()

    def manifiesto(self) -> dict[str, dict[str, Any]]:
        if not self.ruta_manifiesto.exists():
            return {}
        datos: dict[str, dict[str, Any]] = json.loads(
            self.ruta_manifiesto.read_text(encoding="utf-8")
        )
        return datos

    def claves(self, fuente: str) -> list[str]:
        carpeta = self.raiz / fuente
        if not carpeta.exists():
            return []
        return sorted(p.stem for p in carpeta.glob("*.jsonl"))

    def escribir(
        self, fuente: str, clave: str, filas: Iterable[dict[str, Any]]
    ) -> tuple[Particion, Estado]:
        destino = self.ruta(fuente, clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        lineas = [json.dumps(f, ensure_ascii=False, sort_keys=True) for f in filas]
        contenido = ("\n".join(lineas) + "\n") if lineas else ""
        sha = hashlib.sha256(contenido.encode("utf-8")).hexdigest()

        anterior = self.manifiesto().get(f"{fuente}/{clave}")
        if destino.exists() and anterior and anterior["sha256"] == sha:
            return Particion(**anterior), "sin_cambios"

        estado: Estado = "actualizado" if destino.exists() else "nuevo"
        temporal = destino.with_suffix(".jsonl.tmp")
        temporal.write_text(contenido, encoding="utf-8")
        os.replace(temporal, destino)

        particion = Particion(
            fuente=fuente,
            clave=clave,
            filas=len(lineas),
            sha256=sha,
            descargado_en=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        self._registrar(particion)
        return particion, estado

    def _registrar(self, particion: Particion) -> None:
        manifiesto = self.manifiesto()
        manifiesto[f"{particion.fuente}/{particion.clave}"] = asdict(particion)
        self.raiz.mkdir(parents=True, exist_ok=True)
        temporal = self.ruta_manifiesto.with_suffix(".json.tmp")
        temporal.write_text(
            json.dumps(manifiesto, indent=2, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
        os.replace(temporal, self.ruta_manifiesto)
