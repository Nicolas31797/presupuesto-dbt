from datetime import date

import pytest

from presupuesto.almacen import Almacen
from presupuesto.descarga import descargar_casanare, descargar_pgn, periodos_casanare
from presupuesto.fuentes import numero_mes
from tests.conftest import Respuesta, SesionFalsa


def manejador_api(periodos, filas_por_periodo=2):
    def _m(url, params):
        if "$group" in params:
            return Respuesta(200, [{"_a_o": a, "mes": m} for a, m in periodos] + [{"mes": "x"}])
        if "bpij-5vy9" in url:
            return Respuesta(200, [{"codigoentidad": "01", "pagos": "5"}])
        if params["$offset"] != "0":
            return Respuesta(200, [])
        return Respuesta(200, [{"where": params["$where"]}] * filas_por_periodo)

    return _m


def test_numero_mes():
    assert numero_mes(" agosto ") == 8 and numero_mes("SETIEMBRE") == 9
    with pytest.raises(ValueError):
        numero_mes("Smarch")


def test_pgn_una_foto_por_corte(tmp_path, hacer_cliente):
    almacen = Almacen(tmp_path)
    cliente = hacer_cliente(SesionFalsa(manejador=manejador_api([])))
    (r,) = descargar_pgn(cliente, almacen, date(2026, 12, 4))
    assert (r.clave, r.estado, r.filas) == ("corte=2026-12-04", "nuevo", 1)
    assert '"_fecha_corte": "2026-12-04"' in almacen.ruta("pgn", r.clave).read_text("utf-8")
    assert descargar_pgn(cliente, almacen, date(2026, 12, 4))[0].estado == "omitido"
    assert descargar_pgn(cliente, almacen, date(2026, 12, 4), forzar=True)[0].estado == (
        "sin_cambios"
    )


def test_periodos_unen_grafias_del_mismo_mes(hacer_cliente):
    sesion = SesionFalsa(manejador=manejador_api([("2024", "Junio"), ("2024", "junio")]))
    assert periodos_casanare(hacer_cliente(sesion)) == {(2024, 6): ["Junio", "junio"]}


def test_casanare_incremental(tmp_path, hacer_cliente):
    almacen = Almacen(tmp_path)
    periodos = [("2023", "Enero"), ("2024", "Febrero"), ("2024", "marzo")]
    sesion = SesionFalsa(manejador=manejador_api(periodos))
    cliente = hacer_cliente(sesion)

    primera = descargar_casanare(cliente, almacen)
    assert [r.estado for r in primera] == ["nuevo"] * 3
    texto = almacen.ruta("casanare", "periodo=2024-03").read_text("utf-8")
    assert "_a_o='2024' AND mes in('marzo')" in texto and '"_mes": 3' in texto

    segunda = descargar_casanare(cliente, almacen)
    # Los periodos viejos se omiten; el último se vuelve a pedir por si la entidad lo corrigió.
    assert [r.estado for r in segunda] == ["omitido", "omitido", "sin_cambios"]

    solo_2024 = descargar_casanare(cliente, almacen, forzar=True, desde_anio=2024)
    assert [r.clave for r in solo_2024] == ["periodo=2024-02", "periodo=2024-03"]


def test_casanare_sin_periodos(tmp_path, hacer_cliente):
    cliente = hacer_cliente(SesionFalsa(manejador=manejador_api([])))
    assert descargar_casanare(cliente, Almacen(tmp_path)) == []
