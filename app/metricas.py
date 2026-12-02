"""Observabilidad: métricas Prometheus y log de cada petición.

Métricas técnicas (de cada petición HTTP):
- gestor_http_peticiones_total{metodo, ruta, codigo}   contador de peticiones
- gestor_http_errores_total{metodo, ruta, codigo}      contador de respuestas 4xx y 5xx
- gestor_http_duracion_segundos{metodo, ruta}          histograma de latencia
- gestor_http_peticiones_en_curso                      peticiones atendiéndose ahora

Métricas de negocio:
- gestor_tareas_creadas_total                          tareas creadas desde que arrancó la app
- gestor_tareas_completadas_total                      tareas marcadas como completadas
- gestor_tareas_eliminadas_total                       tareas eliminadas
- gestor_tareas{estado}                                tareas actuales por estado (desde la BD)
- gestor_tareas_vencidas                               tareas vencidas actuales (desde la BD)

Información:
- gestor_app_info{version}                             siempre 1; la etiqueta dice qué versión corre

La etiqueta "ruta" usa la plantilla de la ruta (/api/tasks/<int:tarea_id>) y no la
URL real (/api/tasks/57); así no se crea una serie nueva por cada id.
"""

import logging
import time

from flask import Blueprint, Response, g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    Info,
    generate_latest,
)

from .consultas import calcular_estadisticas
from .registro import limpiar_para_log
from .version import __version__

log = logging.getLogger("gestor.peticiones")

# --- Métricas técnicas ---
PETICIONES = Counter(
    "gestor_http_peticiones_total",
    "Total de peticiones HTTP recibidas",
    ["metodo", "ruta", "codigo"],
)
ERRORES = Counter(
    "gestor_http_errores_total",
    "Total de respuestas HTTP con error (4xx y 5xx)",
    ["metodo", "ruta", "codigo"],
)
DURACION = Histogram(
    "gestor_http_duracion_segundos",
    "Tiempo de respuesta de las peticiones HTTP en segundos",
    ["metodo", "ruta"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
EN_CURSO = Gauge("gestor_http_peticiones_en_curso", "Peticiones HTTP que se están atendiendo")

# --- Métricas de negocio ---
TAREAS_CREADAS = Counter("gestor_tareas_creadas_total", "Tareas creadas")
TAREAS_COMPLETADAS = Counter("gestor_tareas_completadas_total", "Tareas marcadas como completadas")
TAREAS_ELIMINADAS = Counter("gestor_tareas_eliminadas_total", "Tareas eliminadas")
TAREAS_POR_ESTADO = Gauge("gestor_tareas", "Tareas actuales por estado", ["estado"])
TAREAS_VENCIDAS = Gauge("gestor_tareas_vencidas", "Tareas vencidas actualmente")

# Patrón "info" de Prometheus: permite ver en Grafana qué versión está desplegada.
INFO_APP = Info("gestor_app", "Información de la aplicación desplegada")
INFO_APP.info({"version": __version__})

bp = Blueprint("metricas", __name__)


def registrar_creacion():
    TAREAS_CREADAS.inc()


def registrar_eliminacion():
    TAREAS_ELIMINADAS.inc()


def registrar_cambio_estado(anterior, nuevo):
    """Cuenta una tarea completada solo cuando pasa a 'completada' (no si ya lo estaba)."""
    if nuevo == "completada" and anterior != "completada":
        TAREAS_COMPLETADAS.inc()


def _ruta_actual():
    return request.url_rule.rule if request.url_rule else "no_encontrada"


def _antes_de_peticion():
    g.inicio_peticion = time.perf_counter()
    EN_CURSO.inc()


def _despues_de_peticion(respuesta):
    inicio = g.pop("inicio_peticion", None)
    if inicio is None:
        return respuesta
    EN_CURSO.dec()
    duracion = time.perf_counter() - inicio
    ruta, metodo, codigo = _ruta_actual(), request.method, respuesta.status_code

    PETICIONES.labels(metodo, ruta, codigo).inc()
    DURACION.labels(metodo, ruta).observe(duracion)
    if codigo >= 400:
        ERRORES.labels(metodo, ruta, codigo).inc()

    # Log de la petición: 5xx como ERROR, 4xx como WARNING y el resto como INFO.
    nivel = logging.ERROR if codigo >= 500 else logging.WARNING if codigo >= 400 else logging.INFO
    log.log(
        nivel,
        "%s %s -> %s (%.1f ms) ip=%s",
        limpiar_para_log(metodo),
        limpiar_para_log(request.full_path.rstrip("?")),
        codigo,
        duracion * 1000,
        limpiar_para_log(request.remote_addr),
    )
    return respuesta


def registrar_metricas(app):
    """Engancha las métricas y el log de peticiones a la aplicación."""
    app.before_request(_antes_de_peticion)
    app.after_request(_despues_de_peticion)
    app.register_blueprint(bp)


@bp.get("/metrics")
def metrics():
    """Endpoint que lee Prometheus. Actualiza las métricas de negocio desde la BD."""
    stats = calcular_estadisticas()
    for estado, cantidad in stats["por_estado"].items():
        TAREAS_POR_ESTADO.labels(estado).set(cantidad)
    TAREAS_VENCIDAS.set(stats["vencidas"])
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
