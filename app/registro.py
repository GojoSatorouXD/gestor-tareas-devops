"""Configuración de logs de la aplicación.

Cada línea incluye fecha y hora, nivel de severidad, origen y descripción, por ejemplo:

    2026-12-03 10:15:02,123 | INFO | gestor | Tarea creada id=5

Se escribe en la salida estándar (stdout): en Docker es la práctica recomendada,
porque el motor de contenedores guarda los logs y se consultan con
``docker compose logs app``.
"""

import logging
import sys

FORMATO = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def limpiar_para_log(valor):
    """Escapa los saltos de línea de un dato que viene del usuario antes de registrarlo.

    Sin esto, una URL como /api%0A2026-01-01 | INFO | ... permitiría escribir líneas
    falsas en el log ("log injection", hallazgo py/log-injection de CodeQL).
    """
    return str(valor).replace("\r", "\\r").replace("\n", "\\n")


def configurar_logs(nivel="INFO"):
    """Configura el logger raíz una sola vez y devuelve el logger de la app."""
    raiz = logging.getLogger()
    if not any(getattr(h, "_gestor", False) for h in raiz.handlers):
        manejador = logging.StreamHandler(sys.stdout)
        manejador.setFormatter(logging.Formatter(FORMATO))
        manejador._gestor = True
        raiz.addHandler(manejador)
    raiz.setLevel(nivel)
    return logging.getLogger("gestor")
