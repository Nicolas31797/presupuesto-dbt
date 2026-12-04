"""Conjuntos de datos que usa el pipeline."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Fuente:
    nombre: str
    dataset: str
    descripcion: str


PGN = Fuente(
    nombre="pgn",
    dataset="bpij-5vy9",
    descripcion="Ejecución del Presupuesto General de la Nación por rubro (MinHacienda). "
    "Foto acumulada del año en curso; se guarda una partición por fecha de corte.",
)

CASANARE = Fuente(
    nombre="casanare",
    dataset="q4qw-wpp2",
    descripcion="Ejecución mensual de gastos de la Gobernación de Casanare. "
    "Una partición por año y mes.",
)

FUENTES: dict[str, Fuente] = {f.nombre: f for f in (PGN, CASANARE)}

MESES: dict[str, int] = {
    "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5, "JUNIO": 6,
    "JULIO": 7, "AGOSTO": 8, "SEPTIEMBRE": 9, "SETIEMBRE": 9, "OCTUBRE": 10,
    "NOVIEMBRE": 11, "DICIEMBRE": 12,
}  # fmt: skip


def numero_mes(nombre: str) -> int:
    """Convierte 'agosto', ' Agosto ' o 'AGOSTO' en 8."""
    clave = nombre.strip().upper()
    if clave not in MESES:
        raise ValueError(f"Mes desconocido: {nombre!r}")
    return MESES[clave]
