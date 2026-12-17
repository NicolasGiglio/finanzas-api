"""Acceso a la base de datos SQLite (una conexión por request)."""
import sqlite3
from datetime import date
from pathlib import Path

import click
from flask import current_app, g


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(con_demo: bool = False) -> None:
    db = get_db()
    db.executescript((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
    if con_demo:
        _cargar_demo(db)
    db.commit()


def _cargar_demo(db: sqlite3.Connection) -> None:
    """Genera 6 meses de movimientos de ejemplo terminando en el mes actual."""
    hoy = date.today()
    plantilla = [
        # (día, descripción, monto, tipo, categoría)
        (1, "Sueldo mensual", 1_250_000, "ingreso", 1),
        (2, "Alquiler departamento", 420_000, "gasto", 4),
        (5, "Compra semanal", 85_000, "gasto", 5),
        (8, "Luz, gas e internet", 64_000, "gasto", 6),
        (10, "Carga SUBE", 25_000, "gasto", 7),
        (12, "Proyecto web freelance", 380_000, "ingreso", 2),
        (14, "Compra semanal", 92_500, "gasto", 5),
        (18, "Cine y cena", 48_000, "gasto", 8),
        (21, "Farmacia", 22_300, "gasto", 9),
        (25, "Compra semanal", 78_900, "gasto", 5),
    ]
    filas = []
    for meses_atras in range(5, -1, -1):
        # Primer día del mes correspondiente (aritmética de meses exacta)
        indice = hoy.year * 12 + hoy.month - 1 - meses_atras
        primero = date(indice // 12, indice % 12 + 1, 1)
        factor = 1 + (5 - meses_atras) * 0.04  # leve inflación mes a mes
        for dia, desc, monto, tipo, cat in plantilla:
            fecha = primero.replace(day=dia)
            if fecha > hoy:
                continue
            filas.append((desc, int(monto * factor * 100), tipo, cat, fecha.isoformat()))
    db.executemany(
        "INSERT INTO transacciones (descripcion, monto_cent, tipo, categoria_id, fecha) VALUES (?, ?, ?, ?, ?)",
        filas,
    )


@click.command("init-db")
@click.option("--demo", is_flag=True, help="Carga datos de ejemplo.")
def init_db_command(demo: bool) -> None:
    """Crea (o recrea) las tablas."""
    init_db(con_demo=demo)
    click.echo("Base de datos inicializada" + (" con datos demo." if demo else "."))


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
