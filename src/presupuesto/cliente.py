"""Cliente mínimo de la API Socrata (SODA) de datos.gov.co, con reintentos."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator
from typing import Any

import requests

log = logging.getLogger(__name__)

Fila = dict[str, Any]
ESTADOS_REINTENTABLES = frozenset({429, 500, 502, 503, 504})


class ErrorDescarga(RuntimeError):
    """La API no respondió bien tras agotar los reintentos, o respondió un error definitivo."""


class ClienteSocrata:
    def __init__(
        self,
        base_url: str = "https://www.datos.gov.co",
        sesion: requests.Session | None = None,
        reintentos: int = 4,
        espera_base: float = 1.0,
        timeout: float = 120.0,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.sesion = sesion or requests.Session()
        self.reintentos = reintentos
        self.espera_base = espera_base
        self.timeout = timeout
        self.dormir = dormir

    def consultar(self, dataset: str, params: dict[str, str]) -> list[Fila]:
        """Una consulta SoQL. Reintenta errores de red, 429 y 5xx con espera exponencial."""
        url = f"{self.base_url}/resource/{dataset}.json"
        for intento in range(1, self.reintentos + 1):
            try:
                resp = self.sesion.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                motivo = f"error de red: {exc}"
            else:
                if resp.status_code == 200:
                    datos = resp.json()
                    if not isinstance(datos, list):
                        raise ErrorDescarga(f"{dataset}: respuesta inesperada {datos!r:.200}")
                    return datos
                if resp.status_code not in ESTADOS_REINTENTABLES:
                    raise ErrorDescarga(f"{dataset}: HTTP {resp.status_code} {resp.text[:200]}")
                motivo = f"HTTP {resp.status_code}"
            if intento == self.reintentos:
                raise ErrorDescarga(f"{dataset}: {motivo} tras {intento} intentos")
            espera = self.espera_base * 2 ** (intento - 1)
            log.warning("%s: %s; reintento %d en %.1fs", dataset, motivo, intento, espera)
            self.dormir(espera)
        raise AssertionError("inalcanzable")  # pragma: no cover

    def paginar(
        self, dataset: str, params: dict[str, str] | None = None, tam_pagina: int = 50_000
    ) -> Iterator[Fila]:
        """Recorre todas las filas con $limit/$offset en orden estable (:id)."""
        base = {"$order": ":id", **(params or {})}
        offset = 0
        while True:
            pagina = self.consultar(
                dataset, {**base, "$limit": str(tam_pagina), "$offset": str(offset)}
            )
            yield from pagina
            if len(pagina) < tam_pagina:
                return
            offset += tam_pagina
