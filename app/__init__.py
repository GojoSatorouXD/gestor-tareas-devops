"""Factory de la aplicación Flask.

``create_app()`` construye una aplicación nueva con la configuración indicada.
Este patrón permite crear una app distinta para pruebas (SQLite en memoria) y
para producción (PostgreSQL) sin cambiar el código.
"""

import atexit
import logging

from flask import Flask, jsonify

from .config import Config
from .extensions import db
from .registro import configurar_logs


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    # Respuestas JSON con tildes y ñ legibles (sin escapes \uXXXX).
    app.json.ensure_ascii = False

    log = configurar_logs(app.config["LOG_LEVEL"])

    db.init_app(app)

    from .rutas.api import bp as api_bp
    from .rutas.salud import bp as salud_bp

    app.register_blueprint(salud_bp)
    app.register_blueprint(api_bp)

    _registrar_manejadores_error(app)

    with app.app_context():
        # Crea las tablas si no existen. Para un proyecto de este tamaño es más
        # simple que usar migraciones (Alembic).
        db.create_all()

    if not app.testing:
        log.info("Aplicación iniciada (base de datos: %s)", db.engine.url.get_backend_name())
        atexit.register(lambda: logging.getLogger("gestor").info("Aplicación detenida"))

    return app


def _registrar_manejadores_error(app):
    """Errores en JSON para la API y registro de excepciones en los logs."""

    @app.errorhandler(404)
    def no_encontrado(error):
        return jsonify(error="Recurso no encontrado"), 404

    @app.errorhandler(405)
    def metodo_no_permitido(error):
        return jsonify(error="Método no permitido"), 405

    @app.errorhandler(500)
    def error_interno(error):
        logging.getLogger("gestor").error("Error interno del servidor: %s", error)
        return jsonify(error="Error interno del servidor"), 500
