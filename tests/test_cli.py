from presupuesto.cli import main
from tests.conftest import Respuesta, SesionFalsa
from tests.test_descarga import manejador_api


def test_cli_descarga_todo(tmp_path, hacer_cliente):
    cliente = hacer_cliente(SesionFalsa(manejador=manejador_api([("2025", "Enero")])))
    args = [
        "descargar",
        "--destino",
        str(tmp_path / "raw"),
        "--logs",
        str(tmp_path / "logs"),
        "--fecha-corte",
        "2026-01-31",
    ]
    assert main(args, cliente=cliente) == 0
    assert (tmp_path / "raw" / "pgn" / "corte=2026-01-31.jsonl").exists()
    assert (tmp_path / "raw" / "casanare" / "periodo=2025-01.jsonl").exists()
    assert "Resumen" in (tmp_path / "logs" / "descarga.log").read_text("utf-8")


def test_cli_falla_con_codigo_1(tmp_path, hacer_cliente):
    cliente = hacer_cliente(SesionFalsa([Respuesta(404, "no existe")]))
    args = [
        "descargar",
        "--fuente",
        "pgn",
        "--destino",
        str(tmp_path),
        "--logs",
        str(tmp_path / "logs"),
        "-v",
    ]
    assert main(args, cliente=cliente) == 1
