from __future__ import annotations

from typing import Any

import pytest
import requests

from presupuesto.cliente import ClienteSocrata


class Respuesta:
    def __init__(self, status: int, datos: Any = None) -> None:
        self.status_code = status
        self._datos = datos
        self.text = str(datos)

    def json(self) -> Any:
        return self._datos


class SesionFalsa:
    """Devuelve respuestas en orden, o calcula una a partir de los parámetros."""

    def __init__(self, respuestas: list[Any] | None = None, manejador: Any = None) -> None:
        self.respuestas = list(respuestas or [])
        self.manejador = manejador
        self.llamadas: list[dict[str, str]] = []

    def get(self, url: str, params: dict[str, str], timeout: float) -> Respuesta:
        self.llamadas.append(dict(params))
        if self.manejador:
            return self.manejador(url, params)
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def esperas() -> list[float]:
    return []


@pytest.fixture
def hacer_cliente(esperas):
    def _hacer(sesion: SesionFalsa, **kw: Any) -> ClienteSocrata:
        return ClienteSocrata(sesion=sesion, dormir=esperas.append, **kw)  # type: ignore[arg-type]

    return _hacer


__all__ = ["Respuesta", "SesionFalsa", "requests"]
