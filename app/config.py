"""Configuración de la aplicación.

Todos los valores sensibles se leen de variables de entorno (principio 12-factor):
el mismo código sirve para desarrollo, pruebas y producción, y nunca se guardan
secretos en el repositorio.
"""

import os
import secrets

from .version import __version__


class Config:
    """Configuración base (desarrollo y producción)."""

    VERSION = __version__

    # Si no se define SECRET_KEY se genera una aleatoria al arrancar.
    # Es seguro (nadie la conoce), pero las sesiones se invalidan al reiniciar.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    # En Docker Compose apunta a PostgreSQL; sin variable usa un SQLite local.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///gestor.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Verifica la conexión antes de usarla (evita errores si PostgreSQL se reinicia).
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

    # Habilita /demo/error y /demo/lento para simular incidentes en la sustentación.
    DEMO_MODE = os.environ.get("DEMO_MODE", "false").strip().lower() in ("1", "true", "si", "yes")

    # Enlaces de la barra lateral a las herramientas de observabilidad. Son URLs que
    # abre el NAVEGADOR del usuario (por eso localhost y no el nombre del servicio).
    GRAFANA_URL = os.environ.get("GRAFANA_URL", "http://localhost:3000")
    PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://localhost:9090")
    REPO_URL = os.environ.get("REPO_URL", "https://github.com/GojoSatorouXD/gestor-tareas-devops")


class TestingConfig(Config):
    """Configuración para pytest: base de datos SQLite en memoria."""

    TESTING = True
    SECRET_KEY = "clave-solo-para-pruebas"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    LOG_LEVEL = "WARNING"
    DEMO_MODE = False
