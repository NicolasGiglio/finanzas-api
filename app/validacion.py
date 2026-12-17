"""Validación de datos de entrada para la API."""
from datetime import date
from decimal import Decimal, InvalidOperation

TIPOS = ("ingreso", "gasto")


class ErrorValidacion(Exception):
    def __init__(self, errores: dict[str, str]):
        super().__init__("Datos inválidos")
        self.errores = errores


def validar_transaccion(datos: dict | None, categorias: dict[int, str]) -> dict:
    """Valida el cuerpo de una transacción y devuelve los valores normalizados.

    `categorias` mapea id de categoría -> tipo ('ingreso' | 'gasto').
    """
    if not isinstance(datos, dict):
        raise ErrorValidacion({"_": "Se esperaba un objeto JSON."})

    errores: dict[str, str] = {}
    limpio: dict = {}

    descripcion = str(datos.get("descripcion", "")).strip()
    if not 2 <= len(descripcion) <= 120:
        errores["descripcion"] = "Debe tener entre 2 y 120 caracteres."
    limpio["descripcion"] = descripcion

    try:
        monto = Decimal(str(datos.get("monto", "")))
        if monto <= 0 or monto > Decimal("999999999") or monto.as_tuple().exponent < -2:
            raise InvalidOperation
        limpio["monto_cent"] = int(monto * 100)
    except (InvalidOperation, ValueError):
        errores["monto"] = "Debe ser un número positivo con hasta 2 decimales."

    tipo = datos.get("tipo")
    if tipo not in TIPOS:
        errores["tipo"] = "Debe ser 'ingreso' o 'gasto'."
    limpio["tipo"] = tipo

    try:
        categoria_id = int(datos.get("categoria_id"))
        if categoria_id not in categorias:
            errores["categoria_id"] = "La categoría no existe."
        elif tipo in TIPOS and categorias[categoria_id] != tipo:
            errores["categoria_id"] = f"La categoría no corresponde a un {tipo}."
        limpio["categoria_id"] = categoria_id
    except (TypeError, ValueError):
        errores["categoria_id"] = "Categoría requerida."

    try:
        limpio["fecha"] = date.fromisoformat(str(datos.get("fecha", ""))).isoformat()
    except ValueError:
        errores["fecha"] = "Fecha inválida (formato YYYY-MM-DD)."

    if errores:
        raise ErrorValidacion(errores)
    return limpio


def validar_mes(valor: str | None) -> str | None:
    """Acepta 'YYYY-MM' o None. Lanza ErrorValidacion si el formato es incorrecto."""
    if valor in (None, ""):
        return None
    try:
        date.fromisoformat(f"{valor}-01")
    except ValueError:
        raise ErrorValidacion({"mes": "Formato esperado YYYY-MM."}) from None
    return valor
