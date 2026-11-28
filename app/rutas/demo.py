"""Endpoints para simular incidentes durante la demo (solo con DEMO_MODE=true).

- /demo/error  -> lanza una excepción no controlada: respuesta 500, traza en los logs,
                  sube la métrica de errores 5xx y puede disparar la alerta de Grafana.
- /demo/lento  -> tarda varios segundos en responder: se ve en la latencia p95/p99.
"""

import logging
import time

from flask import Blueprint, jsonify, request

bp = Blueprint("demo", __name__, url_prefix="/demo")
log = logging.getLogger("gestor")

MAX_SEGUNDOS = 10


class ErrorSimulado(RuntimeError):
    """Excepción usada para simular una falla del servidor."""


@bp.get("/error")
def error():
    log.warning("Simulando un error interno (/demo/error)")
    raise ErrorSimulado("Error simulado para la demo de observabilidad")


@bp.get("/lento")
def lento():
    """Espera ?segundos=N (por defecto 3, máximo 10) antes de responder."""
    try:
        segundos = float(request.args.get("segundos", 3))
    except ValueError:
        segundos = 3.0
    segundos = max(0.0, min(segundos, MAX_SEGUNDOS))
    log.warning("Simulando una respuesta lenta de %.1f s (/demo/lento)", segundos)
    time.sleep(segundos)
    return jsonify(mensaje="Respuesta lenta simulada", segundos=segundos)
