"""Contenido de la página "Acerca del proyecto" (/acerca).

Se separa de la vista para que el texto sea fácil de mantener y de probar.
"""

# Pasos del diagrama: repo -> CI -> seguridad -> GHCR -> compose -> observabilidad.
PASOS = (
    {
        "clave": "repo",
        "titulo": "Repositorio",
        "herramientas": "Git · GitHub · Pull Requests",
        "descripcion": "Una rama por funcionalidad y un Pull Request antes de fusionar a main.",
    },
    {
        "clave": "ci",
        "titulo": "Integración continua",
        "herramientas": "GitHub Actions · ruff · pytest",
        "descripcion": "Lint y pruebas unitarias y de regresión con cobertura mínima del 85 %.",
    },
    {
        "clave": "seguridad",
        "titulo": "Seguridad",
        "herramientas": "Gitleaks · Trivy · CodeQL · Dependabot",
        "descripcion": "Secretos, vulnerabilidades (dependencias e imagen) y análisis de código.",
    },
    {
        "clave": "ghcr",
        "titulo": "Entrega",
        "herramientas": "Docker · GHCR",
        "descripcion": "Si todo pasa, la imagen se publica con etiquetas latest, sha y versión.",
    },
    {
        "clave": "compose",
        "titulo": "Despliegue",
        "herramientas": "Docker Compose · PostgreSQL · Gunicorn",
        "descripcion": "Un solo docker compose up levanta la app, la base de datos y el monitoreo.",
    },
    {
        "clave": "observabilidad",
        "titulo": "Observabilidad",
        "herramientas": "Prometheus · Grafana · Loki",
        "descripcion": "Métricas, logs centralizados, dashboard y alerta de tasa de errores.",
    },
)

RECORRIDO = (
    ("1. Rama y commits", "Se crea feature/<algo> y se hacen commits pequeños en español."),
    ("2. Pull Request", "GitHub Actions ejecuta lint, pruebas, Gitleaks, Trivy y CodeQL."),
    ("3. Merge a main", "Solo con el CI en verde; se conserva el historial con merge commit."),
    ("4. Publicación", "El pipeline construye la imagen, la prueba y la sube a GHCR."),
    ("5. Despliegue", "docker compose pull app && docker compose up -d usa la imagen nueva."),
    (
        "6. Operación",
        "Prometheus recolecta métricas, Loki los logs y Grafana alerta si hay errores.",
    ),
)

REQUISITOS = (
    ("Aplicación funcional", "Flask + PostgreSQL: CRUD, checklist, historial, filtros, exportar."),
    ("Pruebas", "pytest unitarias, integración y regresión; cobertura ≥ 85 % en el CI."),
    ("CI/CD", "GitHub Actions: lint → pruebas → build → push a GHCR solo si todo pasa."),
    ("DevSecOps", "Gitleaks, Trivy (dependencias e imagen), CodeQL y Dependabot."),
    ("Observabilidad", "/metrics, Prometheus, Grafana provisionado con alerta y Loki para logs."),
    ("Logs", "Fecha, nivel y descripción de cada petición, error, inicio y cierre."),
    ("Entregables", "README, evidencias, CHANGELOG, release y la imagen publicada en GHCR."),
)


def enlaces(repo_url, grafana_url, prometheus_url):
    """(texto, url, externo) de los enlaces del pie de la página."""
    return (
        ("Repositorio en GitHub", repo_url, True),
        ("Ejecuciones del pipeline (Actions)", f"{repo_url}/actions", True),
        ("Imagen en GHCR", f"{repo_url}/pkgs/container/gestor-tareas-devops", True),
        ("Releases y CHANGELOG", f"{repo_url}/releases", True),
        ("Dashboard de Grafana", grafana_url, True),
        ("Prometheus", prometheus_url, True),
        ("/health", "/health", False),
        ("/metrics", "/metrics", False),
        ("API REST /api/tasks", "/api/tasks", False),
    )
