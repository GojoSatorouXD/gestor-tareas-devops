# Gestor de Tareas — Trabajo Final DevOps

[![CI/CD](https://github.com/GojoSatorouXD/gestor-tareas-devops/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/GojoSatorouXD/gestor-tareas-devops/actions/workflows/ci-cd.yml)
[![Cobertura](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FGojoSatorouXD%2Fgestor-tareas-devops%2Fbadges%2Fcobertura.json)](https://github.com/GojoSatorouXD/gestor-tareas-devops/actions/workflows/ci-cd.yml)
[![Versión](https://img.shields.io/github/v/release/GojoSatorouXD/gestor-tareas-devops?label=versi%C3%B3n&color=4f46e5)](https://github.com/GojoSatorouXD/gestor-tareas-devops/releases)
[![GHCR](https://img.shields.io/badge/GHCR-gestor--tareas--devops-2496ED?logo=docker&logoColor=white)](https://github.com/GojoSatorouXD/gestor-tareas-devops/pkgs/container/gestor-tareas-devops)
[![CodeQL](https://github.com/GojoSatorouXD/gestor-tareas-devops/actions/workflows/codeql.yml/badge.svg)](https://github.com/GojoSatorouXD/gestor-tareas-devops/actions/workflows/codeql.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)

Proyecto final de la electiva **DevOps** — Institución Universitaria Antonio José Camacho (UNIAJC).
Docente: **Ph.D. Angela María Vargas Arcila**.

Este proyecto lleva una aplicación web a través de un flujo DevOps **integrado, automatizado,
seguro, reproducible y observable**.

- **Integrado y automatizado:** cada cambio pasa por pruebas y controles de seguridad.
- **Entrega continua:** la imagen Docker se publica sola en GHCR cuando todo está en verde.
- **Observable:** el sistema se vigila con métricas, dashboards, alertas y logs.

---

## Contenido
1. [La aplicación](#1-la-aplicación)
2. [Arquitectura](#2-arquitectura)
3. [Tecnologías](#3-tecnologías)
4. [Cómo ejecutarlo](#4-cómo-ejecutarlo)
5. [Pruebas automatizadas](#5-pruebas-automatizadas)
6. [CI/CD con GitHub Actions](#6-cicd-con-github-actions)
7. [Seguridad (DevSecOps)](#7-seguridad-devsecops)
8. [Observabilidad: métricas, dashboard, alertas y logs](#8-observabilidad)
9. [Estructura del repositorio](#9-estructura-del-repositorio)
10. [Flujo de trabajo con Git y participación](#10-flujo-de-trabajo-con-git-y-participación)
11. [Evidencias](#11-evidencias)

---

## 1. La aplicación

**Problema:** organizar tareas personales o académicas y saber de un vistazo qué es urgente
y qué ya se venció.

**Gestor de Tareas** es una aplicación web en **Python + Flask** con:

- **CRUD de tareas**:
  - título y descripción;
  - **prioridad** (baja / media / alta);
  - **estado** (pendiente / en progreso / completada);
  - **fecha límite** y **categoría**.
- **Filtros y búsqueda**: por estado, prioridad, categoría, texto y "solo vencidas".
- Detección de **tareas vencidas**: fecha límite pasada y no completada.
- Página de **estadísticas**: totales por estado, % completadas, vencidas y distribución por prioridad y categoría.
- **Interfaz web** (Jinja + CSS y JavaScript propios, sin CDN: funciona sin internet):
  - **Tablero** de inicio con tarjetas de resumen, % completado, próximas a vencer, vencidas y actividad reciente;
  - **lista de tareas en tabla o Kanban** (arrastrar una tarjeta cambia su estado), con barra de filtros y contador;
  - siempre los mismos 3 botones por tarea (Completar/Reabrir, Editar, Eliminar), modal de confirmación y avisos (*toasts*);
  - formulario con validación visible, estadísticas con gráficos, diseño *responsive* y **modo claro/oscuro**.
- **Detalle de cada tarea** (`/tareas/<id>`):
  - **checklist (subtareas)** con **barra de progreso** (también visible en la tabla y el Kanban);
  - **historial de cambios**: creación, ediciones campo a campo (`prioridad: media → alta`), cambios de estado y del checklist.
- **Lista mejorada**: **búsqueda instantánea** (filtra mientras escribes, sin recargar), **ordenamiento por columnas** y **paginación** (10 / 25 / 50).
- **Exportar a CSV y Excel** (`/tareas/exportar.csv|xlsx`) con los mismos filtros y orden de la lista; protegido contra *CSV/formula injection*.
- Página **Acerca del proyecto** (`/acerca`) con el diagrama del flujo DevOps y la versión desplegada.
- **API REST JSON** con las mismas reglas que la interfaz web.
- **Datos de ejemplo realistas** con el comando `flask semilla` (tareas de universidad, trabajo, personal y devops).
- **`/health`** para healthchecks y **`/metrics`** para Prometheus.

### API REST

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/tasks` | Lista tareas. Filtros: `?estado=&prioridad=&categoria=&q=&vencidas=true`; orden: `?orden=titulo\|categoria\|prioridad\|estado\|fecha\|creada&dir=asc\|desc` |
| `POST` | `/api/tasks` | Crea una tarea (JSON) → `201` |
| `GET` | `/api/tasks/<id>` | Consulta una tarea → `200` / `404` |
| `PUT` / `PATCH` | `/api/tasks/<id>` | Actualiza (total o parcial) → `200` / `400` / `404` |
| `DELETE` | `/api/tasks/<id>` | Elimina → `204` |
| `GET` | `/api/tasks/estadisticas` | Estadísticas en JSON |
| `GET` / `POST` | `/api/tasks/<id>/subtareas` | Checklist con su progreso / agregar un paso (`{"texto": "..."}`) |
| `PATCH` / `DELETE` | `/api/tasks/<id>/subtareas/<sid>` | Marcar (`{"hecha": true}`), renombrar o eliminar un paso |
| `GET` | `/api/tasks/<id>/historial` | Historial de cambios (del más reciente al más antiguo) |
| `GET` | `/health` | `200 {"status":"ok"}` o `503` si la BD no responde |
| `GET` | `/metrics` | Métricas en formato Prometheus |
| `GET` | `/demo/error`, `/demo/lento` | Simulan incidentes. **Solo con `DEMO_MODE=true`** |

Ejemplo:
```bash
curl -X POST localhost:8000/api/tasks -H "Content-Type: application/json" \
  -d '{"titulo":"Preparar sustentación","prioridad":"alta","fecha_limite":"2026-12-03","categoria":"universidad"}'
```

---

## 2. Arquitectura

### Flujo DevOps completo

```mermaid
flowchart LR
    dev["👩‍💻 Desarrollador<br/>rama + Pull Request"] -->|git push| gh[(GitHub)]

    subgraph GA["GitHub Actions — ci-cd.yml"]
        direction TB
        lint["Lint<br/>ruff"]
        test["Pruebas<br/>pytest + cobertura"]
        sec["Seguridad<br/>Gitleaks + Trivy deps"]
        build["Build imagen<br/>+ prueba de humo<br/>(Compose + PostgreSQL)"]
        trivy["Trivy imagen"]
        push["Push a GHCR<br/>latest + sha-commit<br/>+ versión (tag vX.Y.Z)"]
        lint --> build
        test --> build
        sec --> build
        build --> trivy --> push
    end

    gh --> GA
    gh --> codeql["CodeQL<br/>(SAST)"]
    gh --> dependabot["Dependabot<br/>(PRs automáticos)"]
    push --> ghcr[("GHCR<br/>ghcr.io/gojosatorouxd/<br/>gestor-tareas-devops")]
    sec -. SARIF .-> secTab["Security →<br/>Code scanning"]
    trivy -. SARIF .-> secTab
    codeql -.-> secTab

    ghcr -->|docker compose pull / up| runtime

    subgraph runtime["docker compose up"]
        direction TB
        app["app<br/>Flask + Gunicorn<br/>:8000"]
        db[("PostgreSQL 16<br/>:5432")]
        prom["Prometheus<br/>:9090"]
        graf["Grafana<br/>:3000<br/>dashboard + alerta + logs"]
        alloy["Grafana Alloy<br/>(lee docker.sock)"]
        loki[("Loki<br/>:3100")]
        app --> db
        prom -->|scrape /metrics cada 5 s| app
        graf -->|PromQL| prom
        alloy -->|logs de los contenedores| loki
        graf -->|LogQL| loki
    end

    app -->|logs stdout| logs["docker compose logs app"]
    app -. stdout .-> alloy
    user["🧑 Usuario<br/>navegador / API"] --> app
```

### Arquitectura de la aplicación

```mermaid
flowchart TB
    subgraph Flask["app/ (factory create_app)"]
        web["rutas/web.py<br/>tablero, tabla/Kanban, formularios"]
        api["rutas/api.py<br/>API REST"]
        salud["rutas/salud.py<br/>/health"]
        demo["rutas/demo.py<br/>/demo/* (DEMO_MODE)"]
        metricas["metricas.py<br/>/metrics + log por petición"]
        consultas["consultas.py<br/>filtros, vencidas, estadísticas"]
        validacion["validacion.py<br/>reglas de datos"]
        historial["historial.py<br/>registro de cambios"]
        exportar["exportar.py<br/>CSV y Excel"]
        modelo["models.py<br/>Task, Subtarea, Cambio"]
    end
    web --> consultas
    api --> consultas
    web --> validacion
    api --> validacion
    consultas --> modelo
    web --> historial
    api --> historial
    web --> exportar
    historial --> modelo
    metricas --> consultas
    modelo --> pg[(PostgreSQL)]
```

**Decisiones de diseño**

| Decisión | Por qué |
|----------|---------|
| **Factory `create_app()`** | Permite crear una app con SQLite en memoria para las pruebas y otra con PostgreSQL para producción, sin cambiar código. |
| **Lógica compartida** (`consultas.py`, `validacion.py`) | La web y la API usan las mismas reglas: se prueban una sola vez y no se contradicen. |
| **Configuración por variables de entorno** | Nunca hay secretos en el código. El mismo artefacto (imagen) corre en cualquier entorno. |
| **Gunicorn con 1 worker y 4 hilos** | El servidor de desarrollo de Flask no es para producción. Un solo proceso mantiene las métricas de Prometheus consistentes, sin el modo multiproceso. |
| **Etiqueta `ruta` = plantilla de la ruta** | `/api/tasks/<int:tarea_id>` en vez de `/api/tasks/57`: así no se crea una serie de métricas por cada id (alta cardinalidad). |
| **Interfaz sin frameworks ni CDN** | CSS y JS propios en `app/static/`: la demo funciona sin internet y no hay dependencias de terceros que Trivy o Dependabot deban vigilar. El JS es *mejora progresiva*: sin él, todo funciona con formularios normales. |
| **Redirecciones con lista blanca** | Tras una acción se vuelve a la tabla, al Kanban o al tablero según campos ocultos validados contra una lista fija; nunca a una URL enviada por el usuario (evita *open redirect*). |
| **`db.create_all()` al arrancar** | Más simple que las migraciones (Alembic). Las tablas nuevas de la v1.0.0 (`subtareas`, `cambios`) se crean solas; no se alteraron columnas existentes. |
| **El contrato de la API no cambia** | Las subtareas y el historial tienen sus propios recursos; `GET /api/tasks/<id>` devuelve los mismos campos de siempre (prueba de regresión). |
| **Búsqueda instantánea del lado del servidor** | El JavaScript pide la misma página con `fetch()` y reemplaza solo los resultados: el filtrado sigue en un solo lugar (Python) y la URL se puede compartir. |
| **Paginar en Python** | La misma lista filtrada sirve para la tabla, el Kanban y la exportación; con cientos de tareas es suficiente. |

---

## 3. Tecnologías

| Área | Herramienta |
|------|-------------|
| Lenguaje y framework | Python 3.12, Flask 3, Jinja2, openpyxl (Excel) |
| Persistencia | PostgreSQL 16, SQLAlchemy 2 (Flask-SQLAlchemy); SQLite en memoria para pruebas |
| Servidor de producción | Gunicorn |
| Pruebas y calidad | pytest, pytest-cov, ruff |
| Contenedores | Docker (multi-stage, usuario no-root), Docker Compose |
| CI/CD | GitHub Actions, GitHub Container Registry (GHCR) |
| Seguridad | Gitleaks, Trivy, CodeQL, Dependabot, secret scanning de GitHub |
| Observabilidad | prometheus-client, Prometheus 3, Grafana 12, Loki 3.6, Grafana Alloy, logging de Python |
| Versionado | Versionado semántico (`app/version.py`), [CHANGELOG.md](CHANGELOG.md), GitHub Releases |

---

## 4. Cómo ejecutarlo

### Requisitos
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o Docker Engine + Compose v2)
- Git
- Python 3.12+ (solo para las pruebas locales o el script de tráfico)

### Opción A — Todo con un solo comando (recomendado)

```bash
git clone https://github.com/GojoSatorouXD/gestor-tareas-devops.git
cd gestor-tareas-devops
cp .env.example .env          # opcional: cambiar claves, DEMO_MODE=true para la demo
docker compose up -d --build
# Opcional: cargar tareas de ejemplo realistas (borra las existentes)
docker compose exec app flask --app wsgi semilla --reiniciar
```

| Servicio | URL | Notas |
|----------|-----|-------|
| Aplicación | http://localhost:8000 | Tablero web; lista en `/tareas` (tabla o Kanban) y API en `/api/tasks` |
| Métricas | http://localhost:8000/metrics | Formato Prometheus |
| Prometheus | http://localhost:9090 | `Status → Targets` muestra la app en estado UP |
| Grafana | http://localhost:3000 | `admin` / `admin` (o lo definido en `.env`). Dashboard de inicio ya cargado (métricas + logs) |
| Loki | http://localhost:3100/ready | Base de datos de logs (se consulta desde Grafana → Explore) |
| Alloy | http://localhost:12345 | Interfaz del agente que envía los logs a Loki |

```bash
docker compose ps             # estado de los 6 servicios
docker compose logs -f app    # logs de la aplicación
docker compose down           # detener (los datos se conservan)
docker compose down -v        # detener y borrar los datos
```

### Opción B — Usar la imagen publicada en GHCR (sin construir)

```bash
docker compose pull app
docker compose up -d
```
La imagen es pública: `ghcr.io/gojosatorouxd/gestor-tareas-devops:latest`.
También existen `sha-<commit>` por cada publicación y etiquetas de versión (`1.0.0`, `1.0`):
```bash
IMAGEN_APP=ghcr.io/gojosatorouxd/gestor-tareas-devops:1.0.0 docker compose up -d
```

### Opción C — Desarrollo local sin Docker

```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash). En Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app wsgi semilla           # opcional: tareas de ejemplo
flask --app wsgi run --debug       # http://localhost:5000 (usa SQLite local)
```

### Variables de entorno

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `SECRET_KEY` | Firma de las cookies de sesión | Aleatoria en cada arranque |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Credenciales de PostgreSQL; Compose arma la `DATABASE_URL` con ellas | `gestor` / `gestor_local` / `gestor` |
| `DATABASE_URL` | Conexión a la BD (solo sin Docker) | SQLite local |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` | `INFO` |
| `DEMO_MODE` | Habilita `/demo/error` y `/demo/lento` | `false` |
| `TZ` | Zona horaria: define qué día es "hoy" para las tareas vencidas | `America/Bogota` |
| `GRAFANA_URL` / `PROMETHEUS_URL` | Enlaces de la barra lateral (los abre el navegador) | `http://localhost:3000` / `:9090` |
| `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` | Administrador de Grafana | `admin` / `admin` |

---

## 5. Pruebas automatizadas

**256 pruebas** con **pytest**, con **~99 % de cobertura**. El mínimo exigido es 85 %: si la cobertura baja de ahí, el CI falla.

| Tipo | Carpeta | Qué verifica |
|------|---------|--------------|
| Unitarias | `tests/unitarias/` | Modelo (`esta_vencida`, `to_dict`, progreso del checklist), historial, orden y paginación, versión, configuración de monitoreo, validación, filtros, estadísticas, consultas del tablero, formato de fechas, datos de ejemplo, configuración y formato de logs, cada pieza por separado |
| Integración | `tests/integracion/` | API REST (incluye subtareas e historial) y vistas web de punta a punta (HTTP → BD → respuesta): tablero, tabla con orden y paginación, detalle, exportar CSV/Excel, acerca, Kanban, 3 acciones por fila, toasts, formulario y gráficos; `/health`, `/metrics`, logs por petición, endpoints de demo |
| Regresión | `tests/regresion/` y otras carpetas | 30 pruebas marcadas con `@pytest.mark.regresion` que protegen reglas de negocio y **errores ya corregidos** (por ejemplo, el fallo de arranque que encontramos al levantar Docker, el *open redirect*, la *log injection*, la *CSV injection*, el contrato de la API y la estructura del dashboard de Grafana) |

```bash
pip install -r requirements-dev.txt
pytest                                        # todas
pytest --cov=app --cov-report=term-missing    # con cobertura
pytest -m regresion -v                        # solo regresión
ruff check . && ruff format --check .         # lint y formato
```

Las pruebas usan **SQLite en memoria**: cada prueba recibe una base de datos limpia, son rápidas y no necesitan PostgreSQL.
El CI además hace una **prueba de humo** con la imagen real contra PostgreSQL.

---

## 6. CI/CD con GitHub Actions

Archivo: [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). Se ejecuta en cada **push a `main`**, en cada **tag de versión** (`v1.0.0`), en cada **Pull Request** y de forma manual.

```
lint ───────┐
pruebas ────┼──► build-y-publicar
seguridad ──┘    1. build de la imagen
                 2. prueba de humo: docker compose (app + PostgreSQL) → /health, POST y GET
                 3. Trivy escanea la imagen → SARIF + bloqueo si hay CRITICAL corregibles
                 4. push a GHCR con etiquetas latest y sha-<commit>   (solo en main)
                    + 1.0.0 y 1.0 cuando el push es un tag v1.0.0
pruebas ─────────► insignia-cobertura: guarda el % real en la rama "badges" (solo en main)
```

- **Integración continua (CI):**
  - `lint` (ruff), `pruebas` (pytest + cobertura) y `seguridad` (Gitleaks + Trivy) corren **en paralelo**.
  - Cualquier fallo deja el PR en rojo.
- **Entrega continua (CD):**
  - `build-y-publicar` tiene `needs: [lint, pruebas, seguridad]`: **solo se publica si todo pasó**.
  - En los PR la imagen se construye y se prueba, pero **no** se publica.
- **Etiquetas de la imagen:**
  - `latest`: la última versión de `main`;
  - `sha-<commit>`: identifica exactamente qué código generó la imagen; sirve para auditar y para volver atrás (*rollback*);
  - `1.0.0` y `1.0`: versión semántica, solo al publicar un release (el job verifica antes que el tag coincida con `app/version.py`).
- **Buenas prácticas aplicadas:**
  - permisos mínimos (`contents: read`; `packages: write` solo en la publicación);
  - caché de pip y de capas Docker;
  - `concurrency` para cancelar ejecuciones viejas;
  - acciones de terceros fijadas a un hash de commit;
  - los reportes de pruebas y cobertura quedan como artefacto.

Imagen publicada: **https://github.com/GojoSatorouXD/gestor-tareas-devops/pkgs/container/gestor-tareas-devops**

### Versiones y releases

El proyecto usa **versionado semántico** (`MAYOR.MENOR.PARCHE`) y documenta cada versión en
[`CHANGELOG.md`](CHANGELOG.md). Versión actual: **1.0.0** ([release](https://github.com/GojoSatorouXD/gestor-tareas-devops/releases/tag/v1.0.0)).

```bash
# 1. En una rama: subir el número en app/version.py y agregar la sección en CHANGELOG.md
# 2. Pull Request -> CI en verde -> merge a main
gh release create v1.1.0 --target main --title "v1.1.0" --notes-file notas.md
# 3. El tag dispara el pipeline: verifica la versión y publica la imagen :1.1.0 y :1.1
```

La versión desplegada se ve en la barra lateral de la app, en `/acerca` y en Prometheus con
`gestor_app_info{version="1.0.0"}`.

Las **insignias** del inicio de este README son reales: estado del pipeline, cobertura que
publica el propio CI en la rama `badges`, último release y paquete en GHCR.

---

## 7. Seguridad (DevSecOps)

| Riesgo | Herramienta | Dónde | ¿Bloquea? |
|--------|-------------|-------|-----------|
| Secretos en el código **y en todo el historial** | **Gitleaks** | job `seguridad` | ✅ Sí |
| Dependencias de Python vulnerables | **Trivy fs** | job `seguridad` | ✅ HIGH/CRITICAL con parche disponible |
| Vulnerabilidades de la imagen (SO + librerías) | **Trivy image** | job `build-y-publicar` | ✅ CRITICAL con parche; HIGH se reporta |
| Código inseguro (SAST) | **CodeQL** (Python + Actions) | `codeql.yml`, también semanal | Reporta |
| Dependencias desactualizadas o vulnerables | **Dependabot** (pip, Docker, Actions) | `.github/dependabot.yml` | Abre PRs que pasan por el CI |
| Secretos al hacer push | Secret scanning + push protection de GitHub | Configuración del repo | ✅ |

Los resultados de Gitleaks, Trivy y CodeQL se ven en **Security → Code scanning** (formato SARIF).

**Hallazgos reales que encontramos y corregimos durante el proyecto:**
1. **Trivy:** un paquete de Debian con vulnerabilidad HIGH y parche disponible → se agregó `apt-get upgrade` al Dockerfile.
2. **CodeQL:** 5 alertas `actions/unpinned-tag` → las acciones de terceros se fijaron a un hash de commit (PR #21).
3. **Dependabot:** alertas en `pytest` y `python-dotenv` → se fusionaron los PRs de actualización después de pasar el CI.
4. **Gitleaks:** detectó un token *falso* que estaba escrito en el guion de la demo → el guion ahora lo genera al azar, y el hallazgo histórico quedó documentado como falso positivo en `.gitleaksignore`.
5. **Revisión de código:** se evitó un *open redirect* (redirigir a `request.referrer`), protegido con una prueba de regresión.
6. **CodeQL:** 4 alertas de *log injection* (`py/log-injection`) → los datos del usuario se escapan antes de escribirse en el log.
7. **Dependabot:** alerta baja en Flask (`Vary: Cookie`) → actualizado a 3.1.3.

Más detalle en [`SECURITY.md`](SECURITY.md). Además, la imagen corre con el usuario **`appuser` (no root)**.

---

## 8. Observabilidad

### Métricas (`/metrics`)

| Métrica | Tipo | Qué mide |
|---------|------|----------|
| `gestor_http_peticiones_total{metodo,ruta,codigo}` | Counter | Peticiones recibidas |
| `gestor_http_errores_total{metodo,ruta,codigo}` | Counter | Respuestas 4xx y 5xx |
| `gestor_http_duracion_segundos{metodo,ruta}` | Histogram | Latencia (p50 / p95 / p99) |
| `gestor_http_peticiones_en_curso` | Gauge | Peticiones atendiéndose ahora |
| `gestor_tareas_creadas_total` / `_completadas_total` / `_eliminadas_total` | Counter | Actividad de negocio |
| `gestor_tareas{estado}` | Gauge | Tareas actuales por estado (leído de la BD) |
| `gestor_tareas_vencidas` | Gauge | Tareas vencidas actuales |
| `gestor_app_info{version}` | Info | Versión de la app desplegada |

### Prometheus y Grafana (provisionados)
- **Prometheus** ([`monitoreo/prometheus/prometheus.yml`](monitoreo/prometheus/prometheus.yml)) lee `app:8000/metrics` cada 5 s.
- **Grafana** arranca ya configurado, sin clics manuales:
  - **datasources** de Prometheus (métricas) y **Loki** (logs);
  - **dashboard** *Gestor de Tareas – Observabilidad*: estado de la app, peticiones/s, % de errores 5xx, latencia p95, tráfico por ruta, errores por código, métricas de negocio y una fila **Logs (Loki)** (logs por nivel, logs de la app y solo errores/advertencias);
  - **alerta** *Tasa de errores 5xx alta*: más del 5 % de errores durante 30 s.

### Logs
Cada línea tiene **fecha y hora | nivel | origen | mensaje**:
```
2026-11-28 06:46:03,515 | INFO | gestor | Aplicación iniciada (base de datos: postgresql)
2026-11-28 06:46:10,102 | INFO | gestor.peticiones | POST /api/tasks -> 201 (8.3 ms) ip=172.18.0.1
2026-11-28 06:46:11,220 | WARNING | gestor.peticiones | GET /api/tasks/999 -> 404 (2.1 ms) ip=172.18.0.1
2026-11-28 06:46:12,578 | ERROR | gestor | Error interno del servidor en /demo/error: ErrorSimulado: ...
2026-11-28 06:50:41,735 | INFO | gestor | Aplicación detenida
```
- **Qué se registra:**
  - inicio y cierre de la app;
  - **cada petición** (método, ruta, código, duración, IP);
  - operaciones CRUD;
  - errores y **excepciones con su traza**.
- **Nivel según la respuesta:** INFO para respuestas normales, WARNING para 4xx y ERROR para 5xx.
- Los logs van a la salida estándar. Docker los guarda con rotación (3 archivos de 10 MB).

```bash
docker compose logs -f app                    # en vivo
docker compose logs app | grep ERROR          # solo errores
docker compose logs app --since 10m           # últimos 10 minutos
```

### Logs centralizados con Loki

```
app (stdout) ──► Docker ──► Grafana Alloy ──► Loki ──► Grafana (dashboard y Explore)
                          (docker.sock, solo lectura)
```

- **Grafana Alloy** ([`monitoreo/alloy/config.alloy`](monitoreo/alloy/config.alloy)) es el reemplazo oficial de Promtail.
  Descubre los contenedores del proyecto, agrega las etiquetas `servicio`, `contenedor` y `nivel`
  (extraída del formato del log) y los envía a Loki. La app no cambió: sigue escribiendo en stdout.
- **Loki** ([`monitoreo/loki/config.yml`](monitoreo/loki/config.yml)) guarda los logs 7 días.
- Se eligió Alloy y no el *driver* `loki` de Docker porque el driver exige instalar un plugin en cada
  máquina, lo que rompería el "un solo `docker compose up`".

Consultas LogQL útiles (Grafana → Explore → Loki):
```logql
{servicio="app", nivel="ERROR"}                         # solo errores de la app
{servicio="app"} |= "/api/tasks"                        # líneas que contienen un texto
sum by (nivel) (count_over_time({servicio="app"}[1m]))  # líneas por minuto y nivel
```

### Generar tráfico e incidentes
```bash
python scripts/generar_trafico.py --duracion 300 --rps 6                 # tráfico normal
python scripts/generar_trafico.py --duracion 120 --errores 30 --lentas 10   # incidente (requiere DEMO_MODE=true)
```

---

## 9. Estructura del repositorio

```
.
├── app/                      # Aplicación Flask
│   ├── __init__.py           # factory create_app(), manejadores de error
│   ├── config.py             # configuración por variables de entorno
│   ├── models.py             # modelos Task, Subtarea (checklist) y Cambio (historial)
│   ├── historial.py          # registro del historial de cambios
│   ├── exportar.py           # exportación a CSV y Excel
│   ├── acerca.py             # contenido de la página "Acerca del proyecto"
│   ├── version.py            # versión semántica de la app
│   ├── validacion.py         # reglas de validación
│   ├── consultas.py          # filtros, búsqueda, vencidas, estadísticas, tablero
│   ├── formato.py            # fechas en español para las plantillas
│   ├── semilla.py            # comando "flask semilla" (datos de ejemplo)
│   ├── metricas.py           # métricas Prometheus + log por petición
│   ├── registro.py           # formato de logs
│   ├── rutas/                # api.py, web.py, salud.py, demo.py
│   ├── templates/            # Jinja: base, tablero, lista, detalle, formulario, estadísticas, acerca
│   └── static/               # css/estilos.css y js/ propios (sin CDN)
├── tests/                    # unitarias/, integracion/, regresion/
├── monitoreo/                # prometheus/, loki/, alloy/ y grafana/ (provisioning + dashboards)
├── scripts/generar_trafico.py
├── .github/
│   ├── workflows/ci-cd.yml   # CI/CD + Gitleaks + Trivy
│   ├── workflows/codeql.yml  # CodeQL
│   └── dependabot.yml
├── Dockerfile                # multi-stage, usuario no-root, healthcheck
├── docker-compose.yml        # app + PostgreSQL + Prometheus + Loki + Alloy + Grafana
├── gunicorn.conf.py
├── pyproject.toml            # pytest, cobertura y ruff
├── requirements.txt / requirements-dev.txt
├── .env.example              # variables de entorno documentadas (sin secretos)
├── CHANGELOG.md              # versiones (versionado semántico)
├── DEMO.md                   # guion de la sustentación y preguntas probables
├── SECURITY.md               # controles de seguridad
└── evidencias/               # capturas de funcionamiento
```

---

## 10. Flujo de trabajo con Git y participación

- **Una rama y un Pull Request por etapa.** Los PRs se fusionan con *merge commit* para conservar los commits de cada integrante.
- Desde la etapa 5, el PR solo se fusiona con el **CI en verde**.
- Commits pequeños, con mensajes en español.

| # | Rama | Contenido | Responsable |
|---|------|-----------|-------------|
| 0 | `main` | Commit inicial, `.gitignore`, plan | Juan |
| 1 | `feature/app-base` | Factory Flask, configuración, modelo, API REST, `/health`, logs | José Luis |
| 2 | `feature/vistas-web` | Vistas web, filtros, búsqueda, vencidas, estadísticas | Juan |
| 3 | `feature/pruebas` | Pruebas unitarias, integración y regresión, cobertura, ruff | José Luis |
| 4 | `feature/docker` | Dockerfile multi-stage, Gunicorn, Docker Compose con PostgreSQL | Juan |
| 5 | `feature/ci-cd` | GitHub Actions: lint, pruebas, build, prueba de humo, push a GHCR | José Luis |
| 6 | `feature/devsecops` | Gitleaks, Trivy, CodeQL, Dependabot, `SECURITY.md` | Juan |
| 7 | `feature/observabilidad` | `/metrics`, logs por petición, Prometheus, Grafana provisionado y alerta | José Luis |
| 8 | `feature/demo` | Endpoints de incidentes, script de tráfico, `DEMO.md` | Juan |
| 9 | `docs/readme-final` | README final, diagramas, evidencias | José Luis |

**Versión 1.0.0** (después de las 10 etapas, también con commits de ambos):

| Rama | Contenido |
|------|-----------|
| `feature/funcionalidades-app` | Checklist, historial, detalle, exportar CSV/Excel, búsqueda instantánea, orden, paginación y página Acerca |
| `feature/logs-loki` | Loki + Grafana Alloy, datasource y panel de logs |
| `feature/releases` | Versionado semántico, CHANGELOG, imagen por versión e insignias |
| `feature/presentacion` | Carpeta local de diapositivas (ignorada por Git) |
| `docs/actualizar-v1` | README, DEMO.md, preguntas probables y evidencias |

**Integrantes**

| Nombre | GitHub | Etapas |
|--------|--------|--------|
| Juan | [@GojoSatorouXD](https://github.com/GojoSatorouXD) | 0, 2, 4, 6, 8 |
| José Luis | [@Joseluis0221](https://github.com/Joseluis0221) | 1, 3, 5, 7, 9 |

---

## 11. Evidencias

La carpeta [`evidencias/`](evidencias/) contiene las capturas de funcionamiento que pide el enunciado:
pruebas, workflows de CI/CD, imagen publicada, análisis de seguridad, logs y monitoreo en Grafana.
