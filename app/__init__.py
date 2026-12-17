"""Finanzas — API REST de finanzas personales (patrón Application Factory)."""
from pathlib import Path

from flask import Flask, jsonify, send_from_directory


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(
        DATABASE=str(Path(app.instance_path) / "finanzas.sqlite"),
        JSON_SORT_KEYS=False,
    )
    if config:
        app.config.update(config)
    app.json.ensure_ascii = False

    from . import db
    from .api import bp as api_bp

    db.init_app(app)
    app.register_blueprint(api_bp)

    @app.get("/")
    def frontend():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/salud")
    def salud():
        return jsonify(estado="ok")

    return app
