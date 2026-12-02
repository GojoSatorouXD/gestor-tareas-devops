# Evidencias de funcionamiento

El enunciado (sección 5) pide capturas o registros de cada parte del flujo. Guardar
las imágenes en esta carpeta con el nombre indicado y marcar la casilla.

| ✔ | Archivo | Qué debe verse | Dónde obtenerla |
|---|---------|----------------|-----------------|
| ✔ | `01-pruebas-local.png` | `pytest --cov=app` con 256 pruebas en verde y cobertura ~99 % | Terminal |
| ✔ | `02-pruebas-regresion.png` | `pytest -m regresion -v` | Terminal |
| ✔ | `03-ci-verde.png` | Ejecución del workflow **CI/CD** en `main` con todos los jobs en verde | Actions → CI/CD |
| ☐ | `04-ci-rojo.png` | Un PR con pruebas fallando y el job de publicación *skipped* | Actions (demo del guion, paso 4) |
| ☐ | `05-resumen-cobertura.png` | Resumen de cobertura en la ejecución del job Pruebas | Actions → job Pruebas → Summary |
| ✔ | `06-ghcr-paquete.png` | Paquete con las etiquetas `latest`, `sha-<commit>` y `1.0.0` | Packages → gestor-tareas-devops |
| ☐ | `07-gitleaks.png` | Job Seguridad fallando con `leaks found: 1` | Actions (demo, paso 6.1) |
| ☐ | `08-trivy-imagen.png` | Tabla de Trivy en el job de build | Actions → job Build → paso Trivy |
| ☐ | `09-code-scanning.png` | Alertas de Trivy, Gitleaks y CodeQL | Security → Code scanning |
| ✔ | `10-dependabot.png` | PRs automáticos de Dependabot y alertas resueltas | Pull requests / Security → Dependabot |
| ✔ | `11-compose-ps.png` | `docker compose ps` con los 6 servicios arriba | Terminal |
| ✔ | `12-app-web.png` | Tablero con tarjetas de resumen, próximas a vencer y vencidas | http://localhost:8000 |
| ✔ | `12b-tabla.png` | Lista en tabla con filtros, badges y una tarea vencida resaltada | http://localhost:8000/tareas |
| ✔ | `12c-kanban.png` | Vista Kanban con las 3 columnas | http://localhost:8000/tareas?vista=kanban |
| ✔ | `13-estadisticas.png` | Página de estadísticas con gráficos | http://localhost:8000/estadisticas |
| ✔ | `14-prometheus-targets.png` | Target `gestor-app` en estado UP | http://localhost:9090/targets |
| ✔ | `15-grafana-dashboard.png` | Dashboard con tráfico generado por el script | http://localhost:3000 |
| ✔ | `16-grafana-alerta.png` | Alerta *Tasa de errores 5xx alta* en estado **Firing** | Grafana → Alerting → Alert rules |
| ✔ | `17-logs.png` | `docker compose logs app` con INFO, WARNING y ERROR (traza de excepción) | Terminal |
| ✔ | `18-grafana-loki.png` | Fila *Logs (Loki)*: logs por nivel, logs de la app y solo errores | Grafana → dashboard |
| ✔ | `19-release-v1.0.0.png` | Release v1.0.0 con las notas del CHANGELOG | GitHub → Releases |
| ✔ | `20-detalle-checklist.png` | Detalle de una tarea: checklist con progreso e historial | http://localhost:8000/tareas/&lt;id&gt; |
| ✔ | `21-acerca-flujo-devops.png` | Página Acerca con el diagrama del flujo DevOps | http://localhost:8000/acerca |
| ✔ | `22-busqueda-instantanea.png` | Búsqueda instantánea filtrando mientras se escribe | http://localhost:8000/tareas |

> Consejo: para las capturas de Grafana, ejecutar primero
> `python scripts/generar_trafico.py --duracion 300` y, en paralelo,
> `python scripts/generar_trafico.py --duracion 90 --errores 30 --lentas 10` (con `DEMO_MODE=true`).

> Las capturas marcadas con ✔ se tomaron automáticamente (Playwright) sobre el stack real el
> 1 de diciembre de 2026, durante un incidente simulado con `DEMO_MODE=true`. Las que siguen
> pendientes (CI en rojo, Gitleaks, Code scanning) se toman durante la demo en vivo.
