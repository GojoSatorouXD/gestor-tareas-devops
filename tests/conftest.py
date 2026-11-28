"""Fixtures compartidas por todas las pruebas.

Cada prueba recibe una aplicación nueva con una base SQLite en memoria, así las
pruebas son independientes entre sí y no necesitan PostgreSQL.
"""

from datetime import date, timedelta

import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import Task


@pytest.fixture
def app():
    aplicacion = create_app(TestingConfig)
    with aplicacion.app_context():
        yield aplicacion
        db.session.remove()
        db.drop_all()
        # Cierra las conexiones para no dejar recursos abiertos entre pruebas.
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def hoy():
    return date.today()


@pytest.fixture
def crear_tarea(app):
    """Fábrica para crear tareas directamente en la base de datos."""

    def _crear(**campos):
        datos = {"titulo": "Tarea de prueba"}
        datos.update(campos)
        tarea = Task(**datos)
        db.session.add(tarea)
        db.session.commit()
        return tarea

    return _crear


@pytest.fixture
def tareas_variadas(crear_tarea, hoy):
    """Conjunto fijo de tareas para probar filtros y estadísticas."""
    return [
        crear_tarea(
            titulo="Informe mensual",
            prioridad="alta",
            categoria="trabajo",
            fecha_limite=hoy - timedelta(days=3),
        ),
        crear_tarea(
            titulo="Comprar mercado",
            descripcion="Leche y pan",
            prioridad="baja",
            categoria="casa",
            estado="completada",
            fecha_limite=hoy - timedelta(days=1),
        ),
        crear_tarea(
            titulo="Estudiar DevOps",
            prioridad="media",
            categoria="estudio",
            estado="en_progreso",
            fecha_limite=hoy + timedelta(days=5),
        ),
        crear_tarea(titulo="Llamar al banco", prioridad="alta"),
    ]
