import pytest
import requests

from presupuesto.cliente import ErrorDescarga
from tests.conftest import Respuesta, SesionFalsa


def test_consulta_ok(hacer_cliente):
    cliente = hacer_cliente(SesionFalsa([Respuesta(200, [{"a": 1}])]))
    assert cliente.consultar("x", {}) == [{"a": 1}]


def test_reintenta_429_5xx_y_red_con_espera_exponencial(hacer_cliente, esperas):
    sesion = SesionFalsa(
        [
            Respuesta(429),
            requests.ConnectionError("caída"),
            Respuesta(503),
            Respuesta(200, []),
        ]
    )
    assert hacer_cliente(sesion, espera_base=0.5).consultar("x", {}) == []
    assert esperas == [0.5, 1.0, 2.0]


def test_agota_reintentos(hacer_cliente, esperas):
    sesion = SesionFalsa([Respuesta(500)] * 3)
    with pytest.raises(ErrorDescarga, match="tras 3 intentos"):
        hacer_cliente(sesion, reintentos=3).consultar("x", {})
    assert len(esperas) == 2


def test_error_definitivo_no_reintenta(hacer_cliente, esperas):
    with pytest.raises(ErrorDescarga, match="HTTP 400"):
        hacer_cliente(SesionFalsa([Respuesta(400, "mala consulta")])).consultar("x", {})
    assert esperas == []


def test_respuesta_que_no_es_lista(hacer_cliente):
    with pytest.raises(ErrorDescarga, match="inesperada"):
        hacer_cliente(SesionFalsa([Respuesta(200, {"error": True})])).consultar("x", {})


def test_paginar_recorre_paginas_en_orden_estable(hacer_cliente):
    sesion = SesionFalsa(
        [
            Respuesta(200, [{"i": 1}, {"i": 2}]),
            Respuesta(200, [{"i": 3}, {"i": 4}]),
            Respuesta(200, [{"i": 5}]),
        ]
    )
    filas = list(hacer_cliente(sesion).paginar("x", {"$where": "a=1"}, tam_pagina=2))
    assert [f["i"] for f in filas] == [1, 2, 3, 4, 5]
    assert [c["$offset"] for c in sesion.llamadas] == ["0", "2", "4"]
    assert all(c["$order"] == ":id" and c["$where"] == "a=1" for c in sesion.llamadas)
