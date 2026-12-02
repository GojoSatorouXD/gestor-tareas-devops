# Guion de la sustentación — Gestor de Tareas DevOps

**Fecha:** jueves 3 de diciembre de 2026 · **Duración sugerida:** 20–25 minutos
**Integrantes:** Juan (`GojoSatorouXD`) y José Luis (`Joseluis0221`)

> La docente pide **demostrar funcionando**, no solo mostrar código. Cada bloque
> indica quién habla, qué se hace en pantalla y qué decir.

---

## 0. Preparación (30 minutos antes)

1. Abrir **Docker Desktop** y esperar a que esté en verde.
2. En la carpeta del proyecto, crear `.env` a partir del ejemplo y activar el modo demo:
   ```bash
   cp .env.example .env
   # editar .env -> DEMO_MODE=true
   ```
3. Levantar todo con la imagen publicada en GHCR:
   ```bash
   docker compose pull app
   docker compose up -d
   docker compose ps          # los 6 servicios "running", app "healthy"
   ```
4. Cargar las tareas de ejemplo (23 tareas realistas con vencidas y próximas a vencer)
   y luego 1 minuto de tráfico normal para que Grafana tenga datos:
   ```bash
   docker compose exec app flask --app wsgi semilla --reiniciar
   python scripts/generar_trafico.py --duracion 60
   ```
5. Dejar abiertas estas pestañas:
   | Pestaña | URL |
   |---------|-----|
   | App | http://localhost:8000 |
   | Grafana | http://localhost:3000 (admin / la clave del `.env`) |
   | Prometheus | http://localhost:9090/targets |
   | Grafana Explore (Loki) | http://localhost:3000/explore |
   | Repo | https://github.com/GojoSatorouXD/gestor-tareas-devops |
   | Actions | …/actions |
   | Paquete GHCR | https://github.com/GojoSatorouXD/gestor-tareas-devops/pkgs/container/gestor-tareas-devops |
   | Security | …/security/code-scanning |
6. Verificar `gh auth status` (cuenta `GojoSatorouXD`) y tener una terminal en `main` actualizado (`git pull`).

7. Abrir las diapositivas `presentacion/sustentacion-devops.pptx` (no están en el repo: se generan
   localmente; también hay una copia en PDF). Cada diapositiva tiene en las **notas del orador** qué dice
   Juan y qué dice José Luis.

**Plan B (sin internet):** las capturas de `evidencias/` y de las diapositivas muestran cada paso del pipeline.

---

## 1. Problema y arquitectura — *José Luis* (3 min)

- **Problema:** organizar tareas con prioridad, fecha límite y categoría, y saber qué está **vencido**.
- **Lo importante del proyecto** es el flujo DevOps alrededor de la app.
- Mostrar la página **Acerca del proyecto** (http://localhost:8000/acerca) o el diagrama del README y recorrer el flujo:
  1. Push o PR a GitHub.
  2. GitHub Actions: lint, pruebas y seguridad.
  3. Build y prueba de humo.
  4. Trivy.
  5. Publicación en GHCR.
  6. `docker compose` con la imagen publicada.
  7. Prometheus y Grafana, más los logs centralizados en Loki.
- **Tecnologías:**
  - Flask, SQLAlchemy, PostgreSQL y Gunicorn.
  - Docker y Docker Compose.
  - GitHub Actions, GHCR, Gitleaks, Trivy, CodeQL y Dependabot.
  - Prometheus, Grafana, Loki y Grafana Alloy.

## 2. La aplicación funcionando — *Juan* (2 min)

1. **Tablero** (http://localhost:8000): tarjetas de resumen, % completado, próximas a vencer
   y vencidas. Señalar la barra lateral: enlaces directos a Grafana, Prometheus y `/health`.
2. **Tareas** en tabla:
   - usar la barra de filtros (búsqueda, estado, prioridad, categoría, "Solo vencidas") y el contador;
   - mostrar que cada fila tiene **siempre los mismos 3 botones** (Completar/Reabrir, Editar, Eliminar);
   - completar una tarea vencida: aparece el aviso verde y ya no cuenta como vencida;
   - eliminar: se abre el **modal de confirmación**.
3. **Búsqueda instantánea, orden y paginación**: escribir "demo" en el buscador (filtra mientras se
   escribe, sin recargar; la URL cambia), hacer clic en el encabezado *Prioridad* dos veces
   (ascendente/descendente) y pasar a la página 2.
4. **Exportar**: con un filtro aplicado (p. ej. *Pendiente*), descargar **Excel** y abrirlo: mismas
   tareas, encabezado fijo con autofiltro y hoja *Resumen* con los filtros usados.
5. **Detalle con checklist e historial**: abrir *Preparar diapositivas de la sustentación*:
   - marcar un paso del checklist → la barra de progreso sube;
   - agregar un paso nuevo;
   - el **historial** registra cada cambio con fecha y hora;
   - editar la prioridad y ver en el historial `prioridad: alta → media`.
6. Cambiar a **Kanban** y arrastrar una tarjeta de *Pendiente* a *En progreso* (la barra de progreso también aparece en las tarjetas).
7. **Nueva tarea**: enviar el formulario vacío para mostrar la validación; luego crear una
   con fecha límite **ayer**: aparece resaltada como **Vencida**.
8. **Estadísticas**: gráficos por estado (dona), prioridad y categoría. Cambiar a modo oscuro con el botón de la luna.
9. Mostrar la API REST y el health check:
   ```bash
   curl localhost:8000/api/tasks?vencidas=true
   curl "localhost:8000/api/tasks?orden=prioridad&dir=desc"
   curl localhost:8000/api/tasks/1/subtareas      # checklist y progreso (usar un id existente)
   curl localhost:8000/api/tasks/1/historial
   curl localhost:8000/health
   ```

## 3. Pruebas automatizadas — *José Luis* (2 min)

```bash
pytest --cov=app --cov-report=term-missing   # 256 pruebas, cobertura ~99 %
pytest -m regresion -v                       # solo las de regresión
ruff check .                                 # lint
```
- **Unitarias**: modelo, validación, filtros y estadísticas, cada pieza aislada.
- **Integración**: API y web de punta a punta.
- **Regresión**: protegen errores ya corregidos. Ejemplo:
  `test_arranque_fuera_de_modo_pruebas_registra_inicio` cubre un bug real que encontramos al levantar Docker;
  `test_exportar_no_ejecuta_formulas` protege contra *CSV injection* y
  `test_to_dict_de_la_tarea_no_incluye_subtareas` garantiza que la API no cambió su contrato.

## 4. CI: de rojo a verde — *Juan* (4 min)

Rompemos a propósito una regla de negocio y vemos cómo el pipeline lo detiene.

```bash
git checkout main && git pull
git checkout -b demo/ci-rojo
```
En `app/models.py`, dentro de `esta_vencida`, cambiar `self.fecha_limite < hoy` por `self.fecha_limite <= hoy`.
```bash
git commit -am "Demo: romper regla de tareas vencidas"
git push -u origin demo/ci-rojo
gh pr create --title "Demo: CI en rojo" --body "Prueba en vivo del pipeline"
```
- En **Actions**, el job **Pruebas** falla en `test_tarea_que_vence_hoy_no_esta_vencida`.
- **Build y publicación** queda *skipped*: **una imagen con fallas no se publica**.

Corregir y ver el verde:
```bash
git revert --no-edit HEAD
git push
```
- El pipeline pasa a verde.
- Cerrar el PR sin fusionar y borrar la rama:
  ```bash
  gh pr close --delete-branch
  ```

## 5. CD: imagen publicada en GHCR — *José Luis* (2 min)

1. Abrir la ejecución del pipeline en `main`:
   - el job **Build, prueba de humo, Trivy y publicación** con sus pasos;
   - el resumen con las etiquetas publicadas.
2. Abrir la página del **paquete**: las etiquetas `latest`, `sha-<commit>`, `1.0.0` y `1.0`.
   - `sha-<commit>` identifica exactamente qué commit generó la imagen; sirve para *rollback*.
   - `1.0.0` es la versión semántica: mostrar el **release v1.0.0** y `CHANGELOG.md`, y explicar que el
     pipeline verificó que el tag coincide con `app/version.py` antes de publicar.
   - Señalar las **insignias** del README (CI, cobertura real publicada por el CI, versión y GHCR).
3. Mostrar que lo que corre localmente **es la imagen publicada**:
   ```bash
   docker compose images app
   docker pull ghcr.io/gojosatorouxd/gestor-tareas-devops:1.0.0
   curl -s localhost:8000/metrics | grep gestor_app_info   # versión que está corriendo
   ```

## 6. DevSecOps — *Juan* (5 min)

### 6.1 Gitleaks detecta un secreto
```bash
git checkout main && git checkout -b demo/secreto
```
Crear `app/config_secreta.py` con un token **falso** generado al azar (el guion no
incluye el token escrito: si lo tuviera, Gitleaks marcaría este mismo archivo):
```bash
python -c "import secrets; print(f'API_TOKEN_PAGOS = \"{secrets.token_hex(16)}\"')" > app/config_secreta.py
cat app/config_secreta.py
git add . && git commit -m "Demo: token falso"
git push -u origin demo/secreto
gh pr create --title "Demo: secreto expuesto" --body "Gitleaks debe detectarlo"
```
- El job **Seguridad** falla con `leaks found: 1` y la publicación no ocurre.
- Al terminar:
  ```bash
  gh pr close --delete-branch
  ```
- Explicar: el secreto queda en el **historial** de git. En un caso real hay que **revocarlo**, no solo borrarlo.

### 6.2 Trivy detecta una dependencia vulnerable
```bash
git checkout main && git checkout -b demo/vulnerable
echo "requests==2.19.0" >> requirements.txt
git commit -am "Demo: dependencia vulnerable" && git push -u origin demo/vulnerable
gh pr create --title "Demo: dependencia vulnerable" --body "Trivy debe detectarla"
```
- Trivy reporta **CVE-2018-18074 (HIGH)**, corregida en 2.20.0, y el job falla.
- Cerrar el PR y borrar la rama.
- Mostrar también:
  - el log del escaneo de la **imagen** (tabla de Trivy en el job de build);
  - **Security → Code scanning**: resultados de Trivy, Gitleaks y CodeQL;
  - el hallazgo **real** que corregimos:
    - Trivy encontró paquetes de Debian con parche disponible → `apt-get upgrade` en el Dockerfile;
    - CodeQL encontró acciones sin fijar a un hash → las fijamos (PR #21).

### 6.3 Dependabot
- Pestaña **Pull requests**: los PRs automáticos (`deps(pip)`, `deps(actions)`). Cada uno pasa por el CI.
- **Security → Dependabot**: las alertas atendidas.

## 7. Observabilidad: métricas, alertas y logs — *José Luis* (5 min)

1. Mostrar http://localhost:8000/metrics: las métricas técnicas y de negocio.
2. En **Prometheus**:
   - `Status → Targets`: `gestor-app` en estado **UP**;
   - consultar `gestor_tareas`.
3. En **Grafana**, abrir el dashboard *Gestor de Tareas – Observabilidad*.
4. Generar tráfico normal y mostrar cómo se mueven las gráficas:
   ```bash
   python scripts/generar_trafico.py --duracion 600 --rps 6
   ```
   - Crear una tarea desde la web y ver que sube *Pendientes* y *Creadas*: **las métricas corresponden al uso real**.
5. **Incidente simulado**: en otra terminal,
   ```bash
   python scripts/generar_trafico.py --duracion 120 --rps 6 --errores 30 --lentas 10
   ```
   - El panel **Tasa de errores 5xx** sube (≈25–30 %) y la **latencia p95/p99** también.
   - En **Alerting → Alert rules**, *Tasa de errores 5xx alta* pasa de **Normal → Pending → Firing** (en unos 40 s).
6. **Logs**: investigar el incidente.
   ```bash
   docker compose logs -f app                       # en vivo
   docker compose logs app | grep ERROR             # solo errores
   docker compose logs app --since 5m | grep " 500 "
   ```
   - Cada línea tiene **fecha y hora | nivel | origen | mensaje**.
   - Se ven el inicio y cierre de la app, cada petición (método, ruta, código, duración, IP) y las excepciones con su traza.
7. **Logs centralizados en Grafana (Loki)** — el tercer pilar en la misma herramienta:
   - Bajar en el dashboard a la fila **Logs (Loki)**:
     - *Logs por nivel*: la franja roja de **ERROR** crece justo cuando sube la tasa de 5xx
       (métricas y logs cuentan la misma historia).
     - *Solo errores y advertencias*: las líneas `GET /demo/error -> 500` y la excepción.
   - En **Explore** (datasource *Loki*) escribir consultas LogQL:
     ```logql
     {servicio="app", nivel="ERROR"}
     {servicio="app"} |= "/demo/error"
     sum by (nivel) (count_over_time({servicio="app"}[1m]))
     {servicio="db"}
     ```
   - Explicar el flujo: la app escribe en **stdout** → Docker guarda el log → **Alloy** lo lee por el
     `docker.sock` (solo lectura), extrae el **nivel** → lo envía a **Loki** → **Grafana** lo consulta.
     La app no cambió nada: es el mismo log de `docker compose logs app`.
   - Opcional: http://localhost:12345 muestra el pipeline de Alloy (descubrir → etiquetar → enviar).
8. Al detener el script de errores, la alerta vuelve a **Normal**.

## 8. Cierre: el flujo integrado — *ambos* (1 min)

> "Un cambio de código pasa por lint, pruebas y controles de seguridad. Solo si todo está en
> verde se construye, se prueba con PostgreSQL, se escanea y se publica la imagen en GHCR con
> su hash. Esa misma imagen es la que corre con Docker Compose, y Prometheus y Grafana nos
> dicen en tiempo real si está sana; Loki nos muestra en el mismo Grafana los logs que dicen por qué falla."

---

## Comandos de emergencia

| Problema | Solución |
|----------|----------|
| Un contenedor no arranca | `docker compose logs <servicio>` y luego `docker compose up -d --force-recreate` |
| El puerto 8000/3000/9090 está ocupado | Cerrar el programa que lo usa o cambiar el puerto en `docker-compose.yml` |
| Grafana sin datos | Revisar http://localhost:9090/targets y generar tráfico |
| Panel de logs vacío | `docker compose logs alloy` y `curl localhost:3100/ready` (Loki tarda ~15 s en estar listo) |
| Empezar de cero | `docker compose down -v && docker compose up -d` (borra los datos) |
| Sin internet para `pull` | `docker compose up -d --build` (construye la imagen localmente) |

---

## Preguntas probables de la docente (y quién responde)

### Aplicación — *José Luis*
- **¿Por qué el patrón factory (`create_app`)?** Para crear una app con SQLite en memoria en las pruebas y otra con PostgreSQL en producción sin cambiar código; solo cambian las variables de entorno.
- **¿Qué hace exactamente `/health`?** Ejecuta `SELECT 1` en la base de datos: `200` si responde, `503` si no. Lo usa el `HEALTHCHECK` de Docker y la prueba de humo del CI.
- **¿Cómo crearon las tablas nuevas (subtareas, historial) sin migraciones?** `db.create_all()` crea las tablas que no existen al arrancar. No alteramos columnas existentes; para cambios de columnas usaríamos Alembic.
- **¿Agregar el checklist rompió la API?** No: las subtareas tienen su propio recurso (`/api/tasks/<id>/subtareas`) y una prueba de regresión verifica que `GET /api/tasks/<id>` devuelve los mismos campos.
- **¿Cómo funciona el historial?** Cada creación, edición, cambio de estado o del checklist agrega una fila en `cambios` dentro de la MISMA transacción: si el cambio falla, tampoco queda en el historial.

### Interfaz — *Juan*
- **¿La búsqueda instantánea filtra en el navegador?** No. El JavaScript pide la misma página al servidor con `fetch()` y reemplaza solo los resultados. El filtrado está en un solo lugar (Python), la URL se actualiza y sin JavaScript todo funciona igual.
- **¿Por qué paginar en Python y no en SQL?** La misma lista filtrada se usa para la tabla, el Kanban y la exportación; con cientos de tareas es suficiente. Con millones usaríamos `LIMIT/OFFSET` en SQL.
- **¿Qué es la *CSV injection*?** Un texto como `=HYPERLINK(...)` se ejecutaría como fórmula al abrir el archivo en Excel. Los valores que empiezan por `= + - @` se guardan con un apóstrofo y se ven como texto.

### Pruebas — *José Luis*
- **¿Diferencia entre prueba unitaria y de regresión?** La unitaria prueba una pieza aislada; la de regresión protege un comportamiento que ya funcionaba o un error ya corregido para que no vuelva (`pytest -m regresion`).
- **¿Por qué SQLite en las pruebas si producción usa PostgreSQL?** Son rápidas y aisladas; la compatibilidad con PostgreSQL la verifica la prueba de humo del CI con la imagen real.
- **¿Qué pasa si la cobertura baja del 85 %?** `fail_under = 85` en `pyproject.toml`: el job de pruebas falla y la imagen no se publica.

### Docker — *Juan*
- **¿Por qué multi-stage?** La etapa de construcción tiene compiladores; la final solo copia lo necesario: imagen más pequeña y con menos superficie de ataque.
- **¿Por qué usuario no-root?** Si alguien compromete la app, no tiene privilegios de root dentro del contenedor.
- **¿Cómo espera la app a PostgreSQL?** `depends_on` con `condition: service_healthy` y el healthcheck `pg_isready` de la base de datos.

### CI/CD y versiones — *José Luis*
- **¿Cómo garantizan que solo se publica si las pruebas pasan?** El job de publicación tiene `needs: [lint, pruebas, seguridad]`; si uno falla, queda *skipped*.
- **¿Para qué sirve la etiqueta `sha-<commit>`?** Trazabilidad: sabemos qué código exacto corre y podemos volver a una imagen anterior (*rollback*).
- **¿Qué es el versionado semántico?** `MAYOR.MENOR.PARCHE`: mayor si se rompe la compatibilidad, menor para funcionalidades nuevas, parche para correcciones. Al crear el tag `v1.0.0` el pipeline verifica que coincida con `app/version.py` y publica `1.0.0` y `1.0`.
- **¿La insignia de cobertura es real?** Sí: el job `insignia-cobertura` guarda el porcentaje del CI en la rama `badges` y shields.io lo lee.
- **¿Es entrega continua o despliegue continuo?** Entrega continua: la imagen queda publicada y lista; el despliegue es `docker compose pull && up`. El despliegue automático a un servidor sería el siguiente paso.

### DevSecOps — *Juan*
- **¿Qué encontró cada herramienta?** Trivy: un paquete de Debian vulnerable (se actualizó la imagen). CodeQL: acciones sin fijar a hash, *open redirect* y *log injection*. Dependabot: actualizaciones de Flask, pytest y python-dotenv. Gitleaks: un token falso del guion (documentado como falso positivo).
- **¿Dónde se ven los resultados?** En *Security → Code scanning* (SARIF) y en el log de cada job.
- **¿Montar `docker.sock` en Alloy no es riesgoso?** Sí da acceso a Docker; por eso se monta en **solo lectura**, solo en el entorno local y solo para leer logs. En un servidor real se usaría el driver de logging o un agente con permisos limitados.

### Observabilidad y logs — *José Luis* (métricas) y *Juan* (logs)
- **¿Diferencia entre métricas y logs?** Las métricas son números agregados en el tiempo (cuántos errores por segundo); los logs son eventos individuales con detalle (qué petición falló y por qué). La métrica avisa; el log explica.
- **¿Por qué la etiqueta `ruta` usa la plantilla y no la URL real?** Para no crear una serie por cada id (alta cardinalidad).
- **¿Cómo funciona la alerta?** Calcula el % de respuestas 5xx del último minuto; si supera 5 % durante 30 s pasa de *Pending* a *Firing*.
- **¿Por qué Alloy y no Promtail o el driver de Docker?** Promtail llegó a fin de soporte y Alloy es su reemplazo oficial. El driver `loki` exige instalar un plugin en cada máquina, lo que rompe el "un solo `docker compose up`".
- **¿Cómo se obtiene el nivel del log en Loki?** Alloy aplica una expresión regular al formato `fecha | NIVEL | origen | mensaje` y guarda `nivel` como etiqueta.
- **¿Cuánto tiempo se guardan?** Métricas y logs, 7 días (`retention_period` en Loki y `retention.time` en Prometheus).

