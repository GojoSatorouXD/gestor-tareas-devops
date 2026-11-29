"""Factory de la aplicación Flask.

``create_app()`` construye una aplicación nueva con la configuración indicada.
Este patrón permite crear una app distinta para pruebas (SQLite en memoria) y
para producción (PostgreSQL) sin cambiar el código.
"""

import atexit
import logging

from flask import Flask, jsonify, render_template, request

from .config import Config
from .extensions import db
from .registro import configurar_logs, limpiar_para_log


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    # Respuestas JSON con tildes y ñ legibles (sin escapes \uXXXX).
    app.json.ensure_ascii = False

    log = configurar_logs(app.config["LOG_LEVEL"])

    db.init_app(app)

    from .rutas.api import bp as api_bp
    from .rutas.salud import bp as salud_bp
    from .rutas.web import bp as web_bp

    app.register_blueprint(salud_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)

    from .formato import registrar_filtros

    registrar_filtros(app)

    from .metricas import registrar_metricas

    registrar_metricas(app)

    # Endpoints para simular incidentes en la demo: SOLO existen con DEMO_MODE=true.
    # En producción ni siquiera se registran (responden 404).
    if app.config["DEMO_MODE"]:
        from .rutas.demo import bp as demo_bp

        app.register_blueprint(demo_bp)
        log.warning("DEMO_MODE activo: endpoints /demo/error y /demo/lento habilitados")

    _registrar_manejadores_error(app)

    # Comando "flask semilla" para cargar tareas de ejemplo realistas.
    from .semilla import comando_semilla

    app.cli.add_command(comando_semilla)

    with app.app_context():
        # Crea las tablas si no existen. Para un proyecto de este tamaño es más
        # simple que usar migraciones (Alembic).
        db.create_all()
        # db.engine necesita el contexto de la aplicación: por eso va dentro del "with".
        motor = db.engine.url.get_backend_name()

    if not app.testing:
        log.info("Aplicación iniciada (base de datos: %s)", motor)
        atexit.register(lambda: logging.getLogger("gestor").info("Aplicación detenida"))

    return app


def _es_peticion_json():
    """True si la petición es para la API o un endpoint técnico (no para el navegador)."""
    return request.path.startswith(("/api", "/health", "/demo"))


def _respuesta_error(codigo, mensaje):
    """JSON para la API; página HTML para las vistas web."""
    if _es_peticion_json():
        return jsonify(error=mensaje), codigo
    return render_template("error.html", codigo=codigo, mensaje=mensaje), codigo


def _registrar_manejadores_error(app):
    """Errores en JSON (API) o HTML (web) y registro de excepciones en los logs."""

    @app.errorhandler(404)
    def no_encontrado(error):
        return _respuesta_error(404, "Recurso no encontrado")

    @app.errorhandler(405)
    def metodo_no_permitido(error):
        return _respuesta_error(405, "Método no permitido")

    @app.errorhandler(500)
    def error_interno(error):
        # original_exception es la excepción real (la traza completa ya la registra Flask).
        causa = getattr(error, "original_exception", None) or error
        logging.getLogger("gestor").error(
            "Error interno del servidor en %s: %s: %s",
            limpiar_para_log(request.path),
            type(causa).__name__,
            limpiar_para_log(causa),
        )
        return _respuesta_error(500, "Error interno del servidor")
