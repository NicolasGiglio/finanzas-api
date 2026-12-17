"""Endpoints REST de la API de finanzas personales."""
import csv
import io
from datetime import date

from flask import Blueprint, Response, jsonify, request

from .db import get_db
from .validacion import ErrorValidacion, validar_mes, validar_transaccion

bp = Blueprint("api", __name__, url_prefix="/api")


# ---------------------------------------------------------------- helpers
def _a_dict(fila) -> dict:
    d = dict(fila)
    if "monto_cent" in d:
        d["monto"] = d.pop("monto_cent") / 100
    return d


def _categorias_por_tipo() -> dict[int, str]:
    return {f["id"]: f["tipo"] for f in get_db().execute("SELECT id, tipo FROM categorias")}


def _buscar_transaccion(tid: int):
    return get_db().execute(
        """SELECT t.id, t.descripcion, t.monto_cent, t.tipo, t.categoria_id, t.fecha,
                  c.nombre AS categoria, c.color
           FROM transacciones t JOIN categorias c ON c.id = t.categoria_id
           WHERE t.id = ?""",
        (tid,),
    ).fetchone()


def _filtros_transacciones() -> tuple[str, list]:
    """Construye el WHERE a partir de los query params ?mes, ?tipo, ?categoria_id, ?q."""
    condiciones, params = [], []
    if mes := validar_mes(request.args.get("mes")):
        condiciones.append("strftime('%Y-%m', t.fecha) = ?")
        params.append(mes)
    if (tipo := request.args.get("tipo")) in ("ingreso", "gasto"):
        condiciones.append("t.tipo = ?")
        params.append(tipo)
    if (cat := request.args.get("categoria_id", type=int)) is not None:
        condiciones.append("t.categoria_id = ?")
        params.append(cat)
    if q := request.args.get("q", "").strip():
        condiciones.append("t.descripcion LIKE ?")
        params.append(f"%{q}%")
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    return where, params


# ---------------------------------------------------------------- errores
@bp.errorhandler(ErrorValidacion)
def _error_validacion(err: ErrorValidacion):
    return jsonify(error="Datos inválidos", detalles=err.errores), 400


@bp.errorhandler(404)
def _no_encontrado(_err):
    return jsonify(error="Recurso no encontrado"), 404


# ---------------------------------------------------------------- categorías
@bp.get("/categorias")
def listar_categorias():
    filas = get_db().execute("SELECT id, nombre, tipo, color FROM categorias ORDER BY tipo, nombre")
    return jsonify([dict(f) for f in filas])


# ---------------------------------------------------------------- transacciones
@bp.get("/transacciones")
def listar_transacciones():
    where, params = _filtros_transacciones()
    filas = get_db().execute(
        f"""SELECT t.id, t.descripcion, t.monto_cent, t.tipo, t.categoria_id, t.fecha,
                   c.nombre AS categoria, c.color
            FROM transacciones t JOIN categorias c ON c.id = t.categoria_id
            {where}
            ORDER BY t.fecha DESC, t.id DESC""",
        params,
    )
    return jsonify([_a_dict(f) for f in filas])


@bp.get("/transacciones/<int:tid>")
def obtener_transaccion(tid: int):
    fila = _buscar_transaccion(tid)
    if fila is None:
        return _no_encontrado(None)
    return jsonify(_a_dict(fila))


@bp.post("/transacciones")
def crear_transaccion():
    datos = validar_transaccion(request.get_json(silent=True), _categorias_por_tipo())
    db = get_db()
    cur = db.execute(
        "INSERT INTO transacciones (descripcion, monto_cent, tipo, categoria_id, fecha) "
        "VALUES (:descripcion, :monto_cent, :tipo, :categoria_id, :fecha)",
        datos,
    )
    db.commit()
    return jsonify(_a_dict(_buscar_transaccion(cur.lastrowid))), 201


@bp.put("/transacciones/<int:tid>")
def actualizar_transaccion(tid: int):
    if _buscar_transaccion(tid) is None:
        return _no_encontrado(None)
    datos = validar_transaccion(request.get_json(silent=True), _categorias_por_tipo())
    db = get_db()
    db.execute(
        "UPDATE transacciones SET descripcion=:descripcion, monto_cent=:monto_cent, tipo=:tipo, "
        "categoria_id=:categoria_id, fecha=:fecha WHERE id=:id",
        {**datos, "id": tid},
    )
    db.commit()
    return jsonify(_a_dict(_buscar_transaccion(tid)))


@bp.delete("/transacciones/<int:tid>")
def eliminar_transaccion(tid: int):
    db = get_db()
    cur = db.execute("DELETE FROM transacciones WHERE id = ?", (tid,))
    db.commit()
    if cur.rowcount == 0:
        return _no_encontrado(None)
    return "", 204


@bp.get("/transacciones/exportar")
def exportar_csv():
    where, params = _filtros_transacciones()
    filas = get_db().execute(
        f"""SELECT t.fecha, t.descripcion, c.nombre AS categoria, t.tipo, t.monto_cent
            FROM transacciones t JOIN categorias c ON c.id = t.categoria_id
            {where} ORDER BY t.fecha""",
        params,
    )
    buffer = io.StringIO()
    escritor = csv.writer(buffer, delimiter=";")
    escritor.writerow(["Fecha", "Descripción", "Categoría", "Tipo", "Monto"])
    for f in filas:
        escritor.writerow([f["fecha"], f["descripcion"], f["categoria"], f["tipo"], f"{f['monto_cent'] / 100:.2f}"])
    nombre = f"transacciones_{request.args.get('mes') or 'todas'}.csv"
    return Response(
        "﻿" + buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


# ---------------------------------------------------------------- resumen
@bp.get("/resumen")
def resumen():
    """Totales del mes, gastos por categoría y evolución de los últimos 6 meses."""
    mes = validar_mes(request.args.get("mes")) or date.today().strftime("%Y-%m")
    db = get_db()

    totales = db.execute(
        """SELECT COALESCE(SUM(CASE WHEN tipo='ingreso' THEN monto_cent END), 0) AS ingresos,
                  COALESCE(SUM(CASE WHEN tipo='gasto'   THEN monto_cent END), 0) AS gastos
           FROM transacciones WHERE strftime('%Y-%m', fecha) = ?""",
        (mes,),
    ).fetchone()

    por_categoria = db.execute(
        """SELECT c.nombre AS categoria, c.color, SUM(t.monto_cent) AS total
           FROM transacciones t JOIN categorias c ON c.id = t.categoria_id
           WHERE t.tipo = 'gasto' AND strftime('%Y-%m', t.fecha) = ?
           GROUP BY c.id ORDER BY total DESC""",
        (mes,),
    ).fetchall()

    evolucion = db.execute(
        """SELECT strftime('%Y-%m', fecha) AS mes,
                  SUM(CASE WHEN tipo='ingreso' THEN monto_cent ELSE 0 END) AS ingresos,
                  SUM(CASE WHEN tipo='gasto'   THEN monto_cent ELSE 0 END) AS gastos
           FROM transacciones
           WHERE fecha >= date(? || '-01', '-5 months') AND fecha < date(? || '-01', '+1 month')
           GROUP BY 1 ORDER BY 1""",
        (mes, mes),
    ).fetchall()

    ingresos, gastos = totales["ingresos"] / 100, totales["gastos"] / 100
    return jsonify(
        mes=mes,
        ingresos=ingresos,
        gastos=gastos,
        balance=round(ingresos - gastos, 2),
        tasa_ahorro=round((ingresos - gastos) / ingresos * 100, 1) if ingresos else None,
        por_categoria=[{"categoria": f["categoria"], "color": f["color"], "total": f["total"] / 100} for f in por_categoria],
        evolucion=[{"mes": f["mes"], "ingresos": f["ingresos"] / 100, "gastos": f["gastos"] / 100} for f in evolucion],
    )
