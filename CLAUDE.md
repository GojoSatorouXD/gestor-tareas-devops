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
   (tareas creadas, completadas, pendientes, vencidas). Prometheus recolectando; Grafana con datasource
   y dashboard **provisionados** automáticamente.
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
- Quien hace la etapa **abre el PR**; el otro integrante lo **aprueba y fusiona**.
- Claude debe avisar cuándo cambiar de cuenta en `gh` (`gh auth switch`) para abrir, aprobar o fusionar PRs.
- Repositorio remoto: `gestor-tareas-devops` (público).

## Reglas de trabajo (OBLIGATORIAS para Claude)
- **NO** hacer `git push`, **NO** crear repos remotos, **NO** fusionar PRs sin confirmación explícita.
- Una **rama y un PR por etapa**. Commits pequeños, mensajes claros en español.
- Antes de commitear, confirmar con qué identidad (Juan o Joseluis) va el commit.
- Al terminar cada etapa, entregar: **qué se hizo, cómo probarlo y qué podría preguntar la profe**.
- Explicar cada decisión técnica en español, pensando en que se debe defender en la sustentación.
- Preferir soluciones simples y explicables sobre soluciones "ingeniosas".

## Plan por etapas (ramas)
| # | Rama | Contenido | Requisito |
|---|------|-----------|-----------|
| 0 | `main` (commit inicial) | git init, .gitignore, CLAUDE.md, README base | Git |
| 1 | `feature/app-base` | factory Flask, config, modelo Task, CRUD API `/api/tasks`, `/health` | 1 |
| 2 | `feature/vistas-web` | vistas Jinja, filtros/búsqueda, vencidas, estadísticas | 1 |
| 3 | `feature/pruebas` | suite unitaria + regresión, cobertura, ruff | 2 |
| 4 | `feature/docker` | Dockerfile (Gunicorn, usuario no-root), compose app+Postgres | Docker |
| 5 | `feature/ci-cd` | GitHub Actions: lint, tests, build, push GHCR (latest + sha) | 3 |
| 6 | `feature/devsecops` | Gitleaks, Trivy, CodeQL, Dependabot | 4 |
| 7 | `feature/observabilidad` | `/metrics`, Prometheus, Grafana provisionado | 5 |
| 8 | `feature/demo` | script de tráfico, `/demo/*` con DEMO_MODE, DEMO.md | Extras |
| 9 | `docs/readme-final` | README completo, diagrama, ensayo de sustentación | Docs |

## Comandos útiles (se irán completando)
- Pruebas: `pytest --cov=app --cov-report=term-missing`
- Lint: `ruff check .`
- Levantar todo: `docker compose up --build`
