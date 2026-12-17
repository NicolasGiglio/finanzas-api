"""Tests de integración de la API (pytest + cliente de pruebas de Flask)."""
import pytest


def test_salud(client):
    assert client.get("/api/salud").get_json() == {"estado": "ok"}


def test_lista_categorias(client):
    categorias = client.get("/api/categorias").get_json()
    assert len(categorias) == 9
    assert {c["tipo"] for c in categorias} == {"ingreso", "gasto"}


def test_crear_y_obtener(client, nueva):
    creada = nueva()
    assert creada["monto"] == 1500.50
    assert creada["categoria"] == "Supermercado"
    assert client.get(f"/api/transacciones/{creada['id']}").get_json() == creada


def test_montos_sin_error_de_redondeo(client, nueva):
    nueva(monto=0.1)
    nueva(monto=0.2)
    resumen = client.get("/api/resumen?mes=2026-03").get_json()
    assert resumen["gastos"] == 0.3  # con floats sería 0.30000000000000004


@pytest.mark.parametrize("campo, valor", [
    ("descripcion", ""),
    ("monto", -10),
    ("monto", "abc"),
    ("monto", 10.123),
    ("tipo", "otro"),
    ("categoria_id", 999),
    ("fecha", "2026-13-40"),
])
def test_validacion(client, campo, valor):
    datos = {"descripcion": "Ok", "monto": 10, "tipo": "gasto", "categoria_id": 5, "fecha": "2026-03-10", campo: valor}
    resp = client.post("/api/transacciones", json=datos)
    assert resp.status_code == 400
    assert campo in resp.get_json()["detalles"]


def test_categoria_debe_coincidir_con_tipo(client):
    # La categoría 1 (Sueldo) es de ingreso, no puede usarse para un gasto
    resp = client.post("/api/transacciones", json={
        "descripcion": "X", "monto": 10, "tipo": "gasto", "categoria_id": 1, "fecha": "2026-03-10"})
    assert resp.status_code == 400
    assert "categoria_id" in resp.get_json()["detalles"]


def test_body_no_json(client):
    resp = client.post("/api/transacciones", data="hola", content_type="text/plain")
    assert resp.status_code == 400


def test_actualizar(client, nueva):
    t = nueva()
    resp = client.put(f"/api/transacciones/{t['id']}", json={**t, "descripcion": "Editada", "monto": 99})
    assert resp.status_code == 200
    assert resp.get_json()["descripcion"] == "Editada"
    assert resp.get_json()["monto"] == 99


def test_eliminar(client, nueva):
    t = nueva()
    assert client.delete(f"/api/transacciones/{t['id']}").status_code == 204
    assert client.get(f"/api/transacciones/{t['id']}").status_code == 404
    assert client.delete(f"/api/transacciones/{t['id']}").status_code == 404


def test_filtros(client, nueva):
    nueva(fecha="2026-03-01")
    nueva(fecha="2026-04-01", descripcion="Nafta auto", categoria_id=7)
    nueva(tipo="ingreso", categoria_id=1, fecha="2026-04-02", descripcion="Sueldo")

    assert len(client.get("/api/transacciones?mes=2026-04").get_json()) == 2
    assert len(client.get("/api/transacciones?tipo=ingreso").get_json()) == 1
    assert len(client.get("/api/transacciones?q=nafta").get_json()) == 1
    assert client.get("/api/transacciones?mes=abril").status_code == 400


def test_resumen(client, nueva):
    nueva(tipo="ingreso", categoria_id=1, monto=1000, descripcion="Sueldo")
    nueva(monto=300)
    nueva(monto=100, categoria_id=7)
    r = client.get("/api/resumen?mes=2026-03").get_json()
    assert (r["ingresos"], r["gastos"], r["balance"]) == (1000, 400, 600)
    assert r["tasa_ahorro"] == 60.0
    assert [c["categoria"] for c in r["por_categoria"]] == ["Supermercado", "Transporte"]
    assert r["evolucion"][-1]["mes"] == "2026-03"


def test_exportar_csv(client, nueva):
    nueva(descripcion="Café; con punto y coma")
    resp = client.get("/api/transacciones/exportar?mes=2026-03")
    assert resp.mimetype == "text/csv"
    texto = resp.get_data(as_text=True)
    assert '"Café; con punto y coma"' in texto
    assert "1500.50" in texto
