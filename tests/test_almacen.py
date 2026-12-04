import json

from presupuesto.almacen import Almacen


def test_escribe_nuevo_sin_cambios_y_actualizado(tmp_path):
    almacen = Almacen(tmp_path)
    p, estado = almacen.escribir("f", "k", [{"b": 2, "a": 1}])
    assert estado == "nuevo" and p.filas == 1
    linea = almacen.ruta("f", "k").read_text(encoding="utf-8")
    assert linea == '{"a": 1, "b": 2}\n'

    _, estado = almacen.escribir("f", "k", [{"a": 1, "b": 2}])
    assert estado == "sin_cambios"

    p2, estado = almacen.escribir("f", "k", [{"a": 1}, {"a": 3}])
    assert estado == "actualizado" and p2.filas == 2 and p2.sha256 != p.sha256
    assert almacen.manifiesto()["f/k"]["filas"] == 2


def test_no_deja_temporales_y_lista_claves(tmp_path):
    almacen = Almacen(tmp_path)
    assert almacen.claves("f") == [] and almacen.manifiesto() == {}
    almacen.escribir("f", "b", [])
    almacen.escribir("f", "a", [{"x": "ñ"}])
    assert almacen.claves("f") == ["a", "b"]
    assert not list(tmp_path.rglob("*.tmp"))
    assert json.loads(almacen.ruta("f", "a").read_text(encoding="utf-8")) == {"x": "ñ"}


def test_archivo_borrado_se_vuelve_a_escribir(tmp_path):
    almacen = Almacen(tmp_path)
    almacen.escribir("f", "k", [{"a": 1}])
    almacen.ruta("f", "k").unlink()
    _, estado = almacen.escribir("f", "k", [{"a": 1}])
    assert estado == "nuevo"
