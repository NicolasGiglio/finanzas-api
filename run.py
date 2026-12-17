"""Punto de entrada para desarrollo: `python run.py`  (en producción se usa wsgi.py)."""
from pathlib import Path

from app import create_app
from app.db import init_db

app = create_app()

if __name__ == "__main__":
    # Crea la base con datos demo la primera vez
    if not Path(app.config["DATABASE"]).exists():
        with app.app_context():
            init_db(con_demo=True)
    app.run(debug=True, port=5000)
