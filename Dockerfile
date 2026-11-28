# syntax=docker/dockerfile:1
# Imagen del Gestor de Tareas. Build multi-stage:
#   1) "builder": instala las dependencias en una carpeta aparte.
#   2) "final":   copia solo lo necesario para ejecutar -> imagen más pequeña y segura.

# ---------- Etapa 1: dependencias ----------
FROM python:3.12-slim AS builder

WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- Etapa 2: imagen final ----------
FROM python:3.12-slim AS final

LABEL org.opencontainers.image.title="gestor-tareas" \
      org.opencontainers.image.description="Gestor de tareas Flask - Trabajo final DevOps UNIAJC" \
      org.opencontainers.image.source="https://github.com/GojoSatorouXD/gestor-tareas-devops"

# Python sin archivos .pyc y con salida sin buffer (los logs aparecen al instante).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Parches de seguridad del sistema operativo (Trivy reportaba paquetes con
# corrección disponible) y usuario sin privilegios: si alguien compromete la app,
# no es root en el contenedor.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser

WORKDIR /app
COPY --from=builder /install /usr/local
COPY app ./app
COPY wsgi.py gunicorn.conf.py ./

USER appuser

EXPOSE 8000

# Docker marca el contenedor como "unhealthy" si /health deja de responder.
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)" || exit 1

CMD ["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"]
