import pytest

from app import create_app
from app.db import init_db


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite")})
    with app.app_context():
        init_db(con_demo=False)
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def nueva(client):
    """Crea una transacción y devuelve el JSON de respuesta."""
    def _crear(**cambios):
        datos = {"descripcion": "Compra", "monto": 1500.50, "tipo": "gasto", "categoria_id": 5, "fecha": "2026-03-10"}
        datos.update(cambios)
        resp = client.post("/api/transacciones", json=datos)
        assert resp.status_code == 201, resp.get_json()
        return resp.get_json()
    return _crear
