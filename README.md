# Gestor de Tareas — Trabajo Final DevOps

Proyecto final de la electiva **DevOps** (UNIAJC).
Docente: **Angela María Vargas Arcila**.

## Integrantes
| Nombre | GitHub |
|--------|--------|
| Juan | [@GojoSatorouXD](https://github.com/GojoSatorouXD) |
| José Luis | [@Joseluis0221](https://github.com/Joseluis0221) |

## Objetivo
Construir una aplicación web de gestión de tareas en **Python + Flask** y rodearla de un
ciclo DevOps completo:

- Pruebas automatizadas (unitarias y de regresión) con cobertura.
- CI/CD con **GitHub Actions** y publicación de la imagen Docker en **GHCR**.
- Seguridad integrada al pipeline (**DevSecOps**): Gitleaks, Trivy, CodeQL y Dependabot.
- Observabilidad con **Prometheus** y **Grafana**.
- Todo el entorno se levanta con un solo `docker compose up`.

## Plan de trabajo
El proyecto se construye por etapas. Cada etapa tiene su propia rama y su propio Pull Request.

| # | Rama | Contenido |
|---|------|-----------|
| 0 | `main` | Commit inicial: `.gitignore`, `CLAUDE.md`, este README |
| 1 | `feature/app-base` | Aplicación Flask, modelo `Task`, API REST `/api/tasks`, `/health` |
| 2 | `feature/vistas-web` | Vistas web, filtros, búsqueda, tareas vencidas, estadísticas |
| 3 | `feature/pruebas` | Pruebas unitarias y de regresión, cobertura, ruff |
| 4 | `feature/docker` | Dockerfile con Gunicorn y Docker Compose con PostgreSQL |
| 5 | `feature/ci-cd` | Pipeline de GitHub Actions y publicación en GHCR |
| 6 | `feature/devsecops` | Gitleaks, Trivy, CodeQL y Dependabot |
| 7 | `feature/observabilidad` | `/metrics`, Prometheus y Grafana provisionado |
| 8 | `feature/demo` | Script de tráfico, endpoints de incidentes y guion de demo |
| 9 | `docs/readme-final` | Documentación final |

> Este README se completará en la etapa 9 con las instrucciones de instalación, uso y arquitectura.
