"""Reporte estático: 4 gráficos de ejecución por entidad y sector, desde los marts de dbt.

Uso: uv run python scripts/reporte.py [--db data/presupuesto.duckdb] [--salida reporte]
"""

from __future__ import annotations

import argparse
import re
from datetime import date
from html import escape
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

AZUL, AZUL_CLARO, GRIS, NARANJA = "#1f4e79", "#8fb3d9", "#c9ced6", "#d9822b"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 11,
    "svg.fonttype": "none",
})  # fmt: skip


def guardar(fig: plt.Figure, salida: Path, nombre: str) -> None:
    fig.savefig(salida / f"{nombre}.svg")
    fig.savefig(salida / f"{nombre}.png", dpi=110)


def pct(valor: float) -> str:
    return f"{valor:.1%}".replace(".", ",")


def corto(texto: str, n: int = 46) -> str:
    """Acorta nombres de entidad sin volverlos ambiguos: quita el sufijo «- GESTIÓN GENERAL»
    (muchos ministerios lo comparten) y abrevia «MINISTERIO»."""
    texto = re.sub(r"\s*-\s*GESTI[OÓ]N GENERAL$", "", texto.strip(), flags=re.IGNORECASE)
    texto = re.sub(r"^MINISTERIO (DE |DEL )?", "MIN. ", texto)
    texto = texto.replace("DEPARTAMENTO ADMINISTRATIVO", "DEPTO. ADM.")
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def billones(valor: float) -> str:
    return f"{valor / 1e12:,.1f} billones".replace(",", "X").replace(".", ",").replace("X", ".")


def grafico_entidades(con: duckdb.DuckDBPyConnection, corte: date, salida: Path) -> list[tuple]:
    filas = con.execute(
        """select nombre_entidad, apropiacion, pct_comprometido, pct_pagado
           from marts.mart_ejecucion_entidad where fecha_corte = ?
           order by apropiacion desc limit 15""",
        [corte],
    ).fetchall()
    filas = filas[::-1]
    nombres = [f"{corto(f[0])} ({f'{f[1] / 1e12:.1f}'.replace('.', ',')} bn)" for f in filas]
    assert len(set(nombres)) == len(nombres), "etiquetas repetidas"
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(nombres, [f[2] for f in filas], color=AZUL_CLARO, label="Comprometido")
    ax.barh(nombres, [f[3] for f in filas], color=AZUL, height=0.45, label="Pagado")
    ax.xaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_xlim(0, 1.05)
    fig.suptitle(
        "1. Las 15 entidades con más presupuesto: comprometido vs. pagado",
        x=0.01,
        ha="left",
        fontweight="bold",
        fontsize=11,
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False)
    fig.tight_layout()
    guardar(fig, salida, "1-entidades")
    plt.close(fig)
    return filas[::-1]


def grafico_sectores(con: duckdb.DuckDBPyConnection, corte: date, salida: Path) -> list[tuple]:
    filas = con.execute(
        """select nombre_sector, pct_comprometido, pct_obligado, pct_pagado, apropiacion
           from marts.mart_ejecucion_sector
           where fecha_corte = ? and tipo_gasto = 'TOTAL' and apropiacion > 0
           order by pct_pagado""",
        [corte],
    ).fetchall()
    nombres = [corto(f[0], 34) for f in filas]
    assert len(set(nombres)) == len(nombres), "etiquetas repetidas"
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.scatter([f[1] for f in filas], nombres, color=AZUL_CLARO, label="Comprometido", zorder=3)
    ax.scatter([f[2] for f in filas], nombres, color=GRIS, label="Obligado", zorder=3, s=14)
    ax.scatter([f[3] for f in filas], nombres, color=AZUL, label="Pagado", zorder=3)
    for f, n in zip(filas, nombres, strict=True):
        ax.plot([f[3], f[1]], [n, n], color=GRIS, lw=1, zorder=2)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_title("2. Avance por sector: de lo comprometido a lo pagado")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=3, frameon=False)
    ax.grid(axis="x", color="#eee")
    fig.tight_layout()
    guardar(fig, salida, "2-sectores")
    plt.close(fig)
    return filas


def grafico_rezago(con: duckdb.DuckDBPyConnection, corte: date, salida: Path) -> list[tuple]:
    filas = con.execute(
        """select nombre_sector, reservas, cuentas_por_pagar, rezago, pct_rezago
           from marts.mart_ejecucion_sector
           where fecha_corte = ? and tipo_gasto = 'TOTAL'
           order by rezago desc limit 12""",
        [corte],
    ).fetchall()
    filas_inv = filas[::-1]
    nombres = [corto(f[0], 34) for f in filas_inv]
    reservas = [f[1] / 1e12 for f in filas_inv]
    cxp = [f[2] / 1e12 for f in filas_inv]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(nombres, reservas, color=NARANJA, label="Reservas (comprometido sin obligar)")
    ax.barh(nombres, cxp, left=reservas, color=AZUL, label="Cuentas por pagar (obligado sin pagar)")
    for n, r, c, f in zip(nombres, reservas, cxp, filas_inv, strict=True):
        ax.text(r + c, n, f"  {f[4]:.0%} de lo comprometido", va="center", fontsize=8)
    ax.set_xlabel("Billones de pesos")
    ax.set_title("3. Rezago presupuestal por sector (lo comprometido que falta pagar)")
    ax.legend(loc="lower right", frameon=False)
    ax.set_xlim(0, max(r + c for r, c in zip(reservas, cxp, strict=True)) * 1.35)
    fig.tight_layout()
    guardar(fig, salida, "3-rezago")
    plt.close(fig)
    return filas


def grafico_mensual(con: duckdb.DuckDBPyConnection, salida: Path) -> list[tuple]:
    filas = con.execute(
        """select anio, mes, pct_pagado, pct_comprometido from marts.mart_ejecucion_mensual
           where tipo_gasto = 'TOTAL' order by anio, mes"""
    ).fetchall()
    anios = sorted({f[0] for f in filas})
    fig, ax = plt.subplots(figsize=(9, 4.8))
    colores = plt.cm.Blues([0.35 + 0.65 * i / max(1, len(anios) - 1) for i in range(len(anios))])
    for anio, color in zip(anios, colores, strict=True):
        serie = [f for f in filas if f[0] == anio]
        ax.plot(
            [f[1] for f in serie],
            [f[2] for f in serie],
            marker="o",
            ms=3,
            color=color,
            label=str(anio),
            lw=2 if anio == anios[-1] else 1.4,
        )
    ax.set_xticks(range(1, 13), ["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_ylim(0, 1)
    ax.set_title("4. Gobernación de Casanare: % pagado acumulado, mes a mes")
    ax.legend(frameon=False, ncol=len(anios), loc="upper left")
    ax.grid(axis="y", color="#eee")
    fig.tight_layout()
    guardar(fig, salida, "4-casanare-mensual")
    plt.close(fig)
    return filas


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=Path("data/presupuesto.duckdb"))
    parser.add_argument("--salida", type=Path, default=Path("reporte"))
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(args.db), read_only=True)
    corte: date = con.execute("select max(fecha_corte) from marts.fct_ejecucion_pgn").fetchall()[0][
        0
    ]
    total = con.execute(
        """select sum(apropiacion), sum(compromisos)/sum(apropiacion), sum(pagos)/sum(apropiacion),
                  sum(rezago) from marts.mart_ejecucion_sector
           where fecha_corte = ? and tipo_gasto = 'TOTAL'""",
        [corte],
    ).fetchall()[0]

    ent = grafico_entidades(con, corte, args.salida)
    sec = grafico_sectores(con, corte, args.salida)
    rez = grafico_rezago(con, corte, args.salida)
    men = grafico_mensual(con, args.salida)

    baja = sec[:3]
    ultimo = men[-1]
    dic = {f[0]: f[2] for f in men if f[1] == 12}
    hallazgos = [
        f"El PGN tiene {billones(total[0])} de apropiación vigente: al {corte:%d/%m/%Y} va "
        f"{pct(total[1])} comprometido y {pct(total[2])} pagado.",
        f"El rezago (comprometido sin pagar) suma {billones(total[3])}; el sector con más "
        f"rezago es {rez[0][0].title()} ({billones(rez[0][3])}).",
        "Los sectores con menor avance de pago son "
        + ", ".join(f"{s[0].title()} ({s[3]:.0%})" for s in baja)
        + ".",
        f"La entidad con más presupuesto es {ent[0][0].title()} ({billones(ent[0][1])}), con "
        f"{ent[0][3]:.0%} pagado.",
        "Casanare cerró pagando "
        + ", ".join(f"{v:.0%} en {a}" for a, v in sorted(dic.items()))
        + f"; a {ultimo[1]}/{ultimo[0]} lleva {ultimo[2]:.0%}.",
    ]
    graficos = ["1-entidades.svg", "2-sectores.svg", "3-rezago.svg", "4-casanare-mensual.svg"]
    html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ejecución presupuestal de Colombia — reporte</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;
     color:#1d2733;line-height:1.5}}
h1{{font-size:1.6rem;margin-bottom:.2rem}} .sub{{color:#5b6573;margin-top:0}}
img{{width:100%;height:auto;margin:1.5rem 0;border:1px solid #e3e7ec;border-radius:6px}}
li{{margin:.3rem 0}} footer{{color:#5b6573;font-size:.85rem;margin-top:2rem}}
</style></head><body>
<h1>Ejecución presupuestal pública de Colombia</h1>
<p class="sub">Presupuesto General de la Nación con corte al {corte:%d/%m/%Y} y ejecución
mensual de la Gobernación de Casanare. Fuente: datos.gov.co.</p>
<h2>Hallazgos</h2><ul>{"".join(f"<li>{escape(h)}</li>" for h in hallazgos)}</ul>
{"".join(f'<img src="{g}" alt="{escape(g)}">' for g in graficos)}
<footer>Generado por <code>scripts/reporte.py</code> desde los marts de dbt
(<code>mart_ejecucion_entidad</code>, <code>mart_ejecucion_sector</code>,
<code>mart_ejecucion_mensual</code>). Cifras en pesos corrientes, acumuladas en el año.</footer>
</body></html>
"""
    (args.salida / "index.html").write_text(html, encoding="utf-8")
    print("\n".join(hallazgos))


if __name__ == "__main__":
    main()
