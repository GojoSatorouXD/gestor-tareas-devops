# Registro de cambios (CHANGELOG)

Todos los cambios importantes del proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto
usa [Versionado Semántico](https://semver.org/lang/es/): `MAYOR.MENOR.PARCHE`.

| Parte | Cuándo sube | Ejemplo |
|-------|-------------|---------|
| MAYOR | Un cambio rompe la API o la forma de desplegar | `1.4.2` → `2.0.0` |
| MENOR | Se agrega una funcionalidad compatible | `1.4.2` → `1.5.0` |
| PARCHE | Se corrige un error sin cambiar funcionalidades | `1.4.2` → `1.4.3` |

**Cómo se publica una versión:** se actualiza `app/version.py` y este archivo en un Pull Request,
se fusiona a `main` y se crea el release con `gh release create vX.Y.Z`. El pipeline verifica que
el tag coincida con `app/version.py` y publica la imagen en GHCR con las etiquetas `X.Y.Z`, `X.Y`
y `sha-<commit>`.

## [Sin publicar]

## [1.0.0] - 2026-12-01

Primera versión estable, presentada en la sustentación del 3 de diciembre de 2026.

### Agregado

- **Aplicación (Flask + PostgreSQL)**
  - CRUD de tareas con título, descripción, prioridad, estado, fecha límite y categoría.
  - API REST JSON en `/api/tasks` (filtros, búsqueda, orden y estadísticas) y endpoint `/health`.
  - Vistas web: tablero, lista en tabla o Kanban (arrastrar y soltar), formulario con validación,
    estadísticas y modo claro/oscuro, con CSS y JavaScript propios (sin CDN).
  - Detección de tareas **vencidas** y próximas a vencer.
  - **Checklist (subtareas)** por tarea con barra de progreso, también en la API
    (`/api/tasks/<id>/subtareas`).
  - **Historial de cambios** por tarea (creación, ediciones campo a campo, estados y checklist),
    en la vista de detalle y en `/api/tasks/<id>/historial`.
  - **Exportar a CSV y Excel** respetando filtros y orden, con protección contra
    *CSV/formula injection*.
  - Lista con **búsqueda instantánea**, **ordenamiento por columnas** y **paginación**.
  - Página **Acerca del proyecto** con el diagrama del flujo DevOps.
  - Comando `flask semilla` con 23 tareas de ejemplo, checklists e historial.
  - Versión de la app visible en la interfaz y como métrica `gestor_app_info{version}`.
- **Pruebas**: unitarias, de integración y de regresión con pytest; cobertura mínima del 85 %
  exigida en el CI (actual ≈ 99 %).
- **Contenedores**: Dockerfile multi-stage con Gunicorn y usuario no-root; Docker Compose con
  app, PostgreSQL, Prometheus, Loki, Alloy y Grafana en un solo `docker compose up`.
- **CI/CD (GitHub Actions)**: lint (ruff) → pruebas → seguridad → build → prueba de humo con
  PostgreSQL → Trivy → publicación en GHCR (`latest`, `sha-<commit>` y versión) solo si todo pasa.
  Insignia de cobertura generada por el propio pipeline.
- **DevSecOps**: Gitleaks (secretos), Trivy (dependencias e imagen), CodeQL (código) y
  Dependabot (pip, Docker y Actions); resultados en *Security → Code scanning*.
- **Observabilidad**
  - Métricas Prometheus en `/metrics`: peticiones, latencia, errores HTTP y métricas de negocio.
  - Grafana provisionado: datasources, dashboard y alerta de **tasa de errores 5xx**.
  - **Logs centralizados con Loki + Grafana Alloy** y panel de logs en el dashboard.
  - Logs con fecha y hora, nivel y descripción de cada petición, error, inicio y cierre.
- **Demo**: endpoints `/demo/error` y `/demo/lento` (solo con `DEMO_MODE=true`), script
  `scripts/generar_trafico.py` y guion `DEMO.md`.
- **Documentación**: README completo, CHANGELOG, `SECURITY.md` y carpeta `evidencias/`.

### Seguridad

- Corrección de *open redirect* en las acciones web y de *log injection* (hallazgos de CodeQL).
- Acciones de terceros fijadas a un hash de commit.
- Dependencias actualizadas por Dependabot (Flask, pytest, python-dotenv).

[Sin publicar]: https://github.com/GojoSatorouXD/gestor-tareas-devops/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/GojoSatorouXD/gestor-tareas-devops/releases/tag/v1.0.0
