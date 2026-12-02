# CLAUDE.md — Trabajo Final DevOps (UNIAJC)

## Contexto
- Electiva **DevOps**, UNIAJC. Docente: **Angela María Vargas Arcila**.
- Integrantes: **Juan** (GitHub `GojoSatorouXD`) y **Joseluis0221**.
- **Sustentación en vivo: 3 de diciembre de 2026.** Todo debe ser entendible y explicable por ambos.
- Idioma: **español** en explicaciones, commits, documentación y comentarios de código.

## Proyecto: Gestor de Tareas (Python + Flask)
- CRUD de tareas: título, descripción, prioridad (baja/media/alta), estado (pendiente/en progreso/completada),
  fecha límite, categoría/etiqueta.
- Filtros y búsqueda (estado, prioridad, categoría, texto) y detección de tareas **vencidas**.
- Página de **estadísticas**: totales por estado, % completadas, vencidas.
- Vistas web con Jinja + CSS ligero, y **API REST JSON** en `/api/tasks`.
- Endpoint `/health`.
- **PostgreSQL** + SQLAlchemy (SQLite solo en pruebas).
- Configuración por variables de entorno (`.env.example`); **nunca secretos en el código**.
- Producción con **Gunicorn**.

## Requisitos obligatorios de la docente
1. Aplicación funcional (Flask).
2. Pruebas automatizadas **unitarias y de regresión** con pytest + cobertura (pytest-cov).
3. **CI/CD con GitHub Actions**: lint + pruebas → build de imagen Docker → push a **GHCR** con etiquetas
   `latest` y `sha-<commit>`. **Solo se publica si las pruebas pasan.**
4. **DevSecOps** en el pipeline: **Gitleaks** (secretos), **Trivy** (vulnerabilidades de imagen),
   **CodeQL** (análisis de código), **Dependabot** (dependencias).
5. **Observabilidad**: `/metrics` (Prometheus) con peticiones, latencia, errores HTTP y métricas de negocio
   (tareas creadas, completadas, pendientes, vencidas). Prometheus recolectando; Grafana con datasource,
   dashboard y una **alerta de tasa de errores**, todo **provisionado** automáticamente.
6. **Logs** (sección 3.7 del PDF): registro de eventos con fecha/hora, nivel y descripción; inicio y cierre
   del servicio, cada petición recibida, errores y excepciones. Se consultan con `docker compose logs app`.
7. **Entregables del PDF**: repo, README (propósito, arquitectura, tecnologías, pasos), **evidencias**
   (capturas de pruebas, CI/CD, imagen publicada, análisis de seguridad, logs y Grafana) e imagen en GHCR.
- Todo levanta con **un solo `docker compose up`**: app + PostgreSQL + Prometheus + Grafana.
- Prácticas: Git con ramas por funcionalidad + Pull Requests, Docker, Docker Compose, README completo.

## Extras para la demo
- Script de generación de tráfico (para mover las gráficas de Grafana).
- Endpoints de incidentes **solo si `DEMO_MODE=true`**: `/demo/error` (500) y `/demo/lento` (respuesta lenta).
- `DEMO.md` con el guion: CI rojo→verde, Gitleaks detectando secreto falso, Trivy detectando vulnerabilidad,
  Dependabot, imagen en GHCR, Grafana con tráfico e incidente simulado.

## Entorno
- Windows 11, Git Bash, Docker Desktop, VS Code. Python local 3.14 (la imagen Docker usa una versión estable fija).
- Ambos integrantes trabajan en este mismo PC alternando la identidad de Git **a nivel de repositorio**
  (`git config user.name/user.email`, sin `--global`) para que los commits sean de ambos.

## Identidades de Git y reparto (configurar SOLO en este repo, sin `--global`)
| Integrante | `user.name` | `user.email` | Etapas |
|------------|-------------|--------------|--------|
| Juan | `GojoSatorouXD` | `david4c4d@gmail.com` | pares: 0, 2, 4, 6, 8 |
| José Luis | `Joseluis0221` | `Camiloobregon96@gmail.com` | impares: 1, 3, 5, 7, 9 |

- Antes de **cada** commit: configurar la identidad de quien le toca la etapa
  (`git config user.name "..."` y `git config user.email "..."`) y verificar con `git config user.name`.
- Los PRs se abren y fusionan desde la cuenta `GojoSatorouXD` (ver reglas de trabajo).
- Repositorio remoto: `gestor-tareas-devops` (público).

## Reglas de trabajo (OBLIGATORIAS para Claude)
- **Modo autónomo (desde el 28/11/2026):** Claude construye las etapas 1 a 9 sin pedir confirmación.
  Está autorizado a hacer push, abrir PRs y fusionarlos **solo dentro de este repo**.
- Todo lo de GitHub (push, PRs, merges) se hace con la cuenta `GojoSatorouXD` (única sesión en `gh`).
  No intentar iniciar sesión con la cuenta de José Luis.
- Los **commits** se reparten cerca de 50/50 usando la identidad de Git del dueño de cada etapa
  (configurada solo en este repo y verificada antes de cada commit).
- PRs se fusionan con **merge commit** (no squash) para conservar los commits de cada autor.
- Desde la etapa 5, el CI debe estar en verde antes de fusionar.
- **Sin atribución automática:** no agregar `Co-Authored-By: Claude` ni "Generated with Claude Code" en
  commits, PRs ni archivos (desactivado en `.claude/settings.json`, que no se sube al repo).
- `docs/` (enunciado en PDF) y `.claude/` están en `.gitignore`.
- **No** hacer force push (el único autorizado fue para limpiar el commit inicial).
- Una **rama y un PR por etapa**. Commits pequeños, mensajes claros en español.
- Al terminar cada etapa, entregar: **qué se hizo, cómo probarlo y qué podría preguntar la profe**.
- Explicar cada decisión técnica en español, pensando en que se debe defender en la sustentación.
- Preferir soluciones simples y explicables sobre soluciones "ingeniosas".

## Plan por etapas (ramas)
| # | Rama | Contenido | Requisito |
|---|------|-----------|-----------|
| 0 | `main` (commit inicial) | git init, .gitignore, CLAUDE.md, README base | Git |
| 1 | `feature/app-base` | factory Flask, config, modelo Task, CRUD API `/api/tasks`, `/health`, logging base | 1, 6 |
| 2 | `feature/vistas-web` | vistas Jinja, filtros/búsqueda, vencidas, estadísticas | 1 |
| 3 | `feature/pruebas` | suite unitaria + regresión, cobertura, ruff | 2 |
| 4 | `feature/docker` | Dockerfile (Gunicorn, usuario no-root), compose app+Postgres | Docker |
| 5 | `feature/ci-cd` | GitHub Actions: lint, tests, build, push GHCR (latest + sha) | 3 |
| 6 | `feature/devsecops` | Gitleaks, Trivy, CodeQL, Dependabot | 4 |
| 7 | `feature/observabilidad` | `/metrics`, logs por petición, Prometheus, Grafana provisionado + alerta | 5, 6 |
| 8 | `feature/demo` | script de tráfico, `/demo/*` con DEMO_MODE, DEMO.md | Extras |
| 9 | `docs/readme-final` | README completo, diagrama, carpeta `evidencias/`, ensayo de sustentación | Docs, 7 |

## Comandos útiles
- Pruebas: `pytest --cov=app --cov-report=term-missing` · solo regresión: `pytest -m regresion`
- Lint y formato: `ruff check . && ruff format --check .`
- Levantar todo: `docker compose up -d --build` (app :8000, Prometheus :9090, Grafana :3000, Loki :3100, Alloy :12345)
- Datos de ejemplo: `docker compose exec app flask --app wsgi semilla --reiniciar` (borra y carga 23 tareas)
- Usar la imagen publicada: `docker compose pull app && docker compose up -d`
- Logs: `docker compose logs -f app` · errores: `docker compose logs app | grep ERROR`
- Tráfico para Grafana: `python scripts/generar_trafico.py --duracion 300` (incidente: `--errores 30 --lentas 10`, requiere `DEMO_MODE=true`)
- Imagen: `ghcr.io/gojosatorouxd/gestor-tareas-devops` (etiquetas `latest` y `sha-<commit>`)

## Estado (01/12/2026)
- Etapas 0 a 9 completas y fusionadas en `main`. Guion de la sustentación en `DEMO.md`.
- **v1.0.0 publicada** (release en GitHub + imagen `:1.0.0` en GHCR): checklist, historial, exportar
  CSV/Excel, búsqueda instantánea/orden/paginación, página `/acerca`, Loki + Alloy, CHANGELOG e insignias.
- Diapositivas en `presentacion/` (ignorada por Git): `sustentacion-devops.pptx` y `.pdf`; se regeneran con
  `presentacion/fuentes/capturar.py` y `generar_pptx.py` (Playwright + python-pptx, fuera de requirements).
- Interfaz rediseñada (rama `feature/rediseno-ui`): tablero en `/`, lista tabla/Kanban en `/tareas`,
  CSS/JS propios en `app/static/`, modo claro/oscuro, comando `flask semilla`.
- Pendiente manual: capturas de CI en rojo, Gitleaks y Code scanning (requieren la demo o sesión iniciada) y ensayo de la demo.
