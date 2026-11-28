"""Configuración de Gunicorn (servidor WSGI de producción).

Flask trae un servidor de desarrollo que no está pensado para producción
(un solo hilo, sin manejo robusto de errores). Gunicorn sí lo es.
"""

import os

bind = "0.0.0.0:8000"

# Un solo proceso con varios hilos: suficiente para la carga del proyecto y
# mantiene las métricas de Prometheus en un único proceso (con varios procesos
# habría que usar el "modo multiproceso" de prometheus_client).
workers = 1
threads = int(os.environ.get("GUNICORN_THREADS", "4"))

# Tiempo máximo por petición (segundos) antes de reiniciar el worker.
timeout = 60

# Logs a la salida estándar para que Docker los recoja.
# El access log de Gunicorn se desactiva porque la app ya registra cada petición
# (método, ruta, código, duración e IP) con el formato común de logs.
accesslog = None
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
