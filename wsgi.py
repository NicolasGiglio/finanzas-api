"""Punto de entrada para producción (gunicorn wsgi:app).

Si la base no existe (por ejemplo, en cada reinicio de un hosting con disco efímero),
se crea con datos de demostración.
"""
from pathlib import Path

from app import create_app
from app.db import init_db

app = create_app()

with app.app_context():
    if not Path(app.config["DATABASE"]).exists():
        init_db(con_demo=True)
