"""Datos de ejemplo realistas para la demo (comando ``flask semilla``).

Las fechas límite son relativas al día de hoy (``dias``): así, sin importar
cuándo se ejecute, siempre hay tareas vencidas, tareas que vencen pronto y
tareas sin fecha. Se usan en la sustentación para que el tablero, la vista
Kanban y las estadísticas muestren información con sentido.

Uso:
    flask --app wsgi semilla              # agrega las tareas de ejemplo
    flask --app wsgi semilla --reiniciar  # borra TODO y vuelve a cargarlas
En Docker:
    docker compose exec app flask --app wsgi semilla --reiniciar
"""

import logging
from datetime import date, timedelta

import click

from .extensions import db
from .historial import registrar
from .models import Cambio, Subtarea, Task

log = logging.getLogger("gestor")

# (título, descripción, prioridad, estado, días hasta la fecha límite o None, categoría)
TAREAS_EJEMPLO = [
    # --- universidad ---
    (
        "Preparar diapositivas de la sustentación",
        "Resumir arquitectura, pipeline CI/CD, DevSecOps y observabilidad en 10 diapositivas.",
        "alta",
        "en_progreso",
        4,
        "universidad",
    ),
    (
        "Entregar taller de Bases de Datos II",
        "Normalización hasta 3FN y consultas con JOIN sobre el modelo de la biblioteca.",
        "alta",
        "pendiente",
        -2,
        "universidad",
    ),
    (
        "Estudiar para el parcial de Estadística",
        "Repasar distribuciones binomial y normal, y los ejercicios del capítulo 5.",
        "media",
        "pendiente",
        6,
        "universidad",
    ),
    (
        "Leer artículo sobre DORA metrics",
        "Frecuencia de despliegue, lead time, MTTR y tasa de fallos de cambios.",
        "baja",
        "completada",
        -5,
        "universidad",
    ),
    (
        "Ensayar la demo con José Luis",
        "Cronometrar el guion de DEMO.md: máximo 15 minutos con preguntas.",
        "alta",
        "pendiente",
        3,
        "universidad",
    ),
    (
        "Inscribir materias del próximo semestre",
        "Revisar horarios y cupos de las electivas en el portal académico.",
        "media",
        "pendiente",
        12,
        "universidad",
    ),
    # --- devops ---
    (
        "Configurar alerta de tasa de errores en Grafana",
        "Disparar cuando los 5xx superen el 5 % durante 1 minuto.",
        "alta",
        "completada",
        -3,
        "devops",
    ),
    (
        "Revisar hallazgos de Trivy en la imagen",
        "Actualizar paquetes del sistema y fijar la versión base de Python.",
        "alta",
        "en_progreso",
        1,
        "devops",
    ),
    (
        "Aprobar PR de Dependabot de Flask",
        "Verificar que el CI pase antes de fusionar la actualización.",
        "media",
        "pendiente",
        0,
        "devops",
    ),
    (
        "Documentar el pipeline en el README",
        "Explicar los jobs lint, pruebas, seguridad y build-y-publicar con un diagrama.",
        "media",
        "completada",
        -1,
        "devops",
    ),
    (
        "Agregar panel de latencia p95 al dashboard",
        "Usar histogram_quantile sobre gestor_http_duracion_segundos.",
        "baja",
        "completada",
        None,
        "devops",
    ),
    (
        "Probar restauración del volumen de PostgreSQL",
        "Hacer pg_dump, borrar el contenedor y restaurar para validar el respaldo.",
        "media",
        "pendiente",
        9,
        "devops",
    ),
    (
        "Rotar la SECRET_KEY del entorno de pruebas",
        "Generar una nueva con secrets.token_hex(32) y actualizar el .env.",
        "baja",
        "pendiente",
        None,
        "devops",
    ),
    # --- trabajo ---
    (
        "Enviar informe semanal al coordinador",
        "Avance de los tickets del sprint y bloqueos pendientes.",
        "alta",
        "pendiente",
        -1,
        "trabajo",
    ),
    (
        "Reunión de planeación del sprint",
        "Llevar estimaciones de las historias de usuario del módulo de reportes.",
        "media",
        "completada",
        -4,
        "trabajo",
    ),
    (
        "Corregir error de exportación a Excel",
        "El reporte de ventas falla cuando hay caracteres especiales en el nombre.",
        "alta",
        "en_progreso",
        2,
        "trabajo",
    ),
    (
        "Actualizar la wiki del equipo",
        "Agregar los pasos para levantar el entorno local con Docker Compose.",
        "baja",
        "pendiente",
        15,
        "trabajo",
    ),
    (
        "Revisar el código del compañero nuevo",
        "Dejar comentarios en el Pull Request del formulario de clientes.",
        "media",
        "en_progreso",
        None,
        "trabajo",
    ),
    # --- personal ---
    (
        "Pagar la factura de internet",
        "Vence el plan del mes; pagar por la app del banco para evitar recargo.",
        "alta",
        "pendiente",
        -3,
        "personal",
    ),
    (
        "Pedir cita médica de control",
        "Llamar a la EPS en la mañana para agendar la cita general.",
        "media",
        "pendiente",
        5,
        "personal",
    ),
    (
        "Renovar la licencia de conducción",
        "Reunir el examen médico y el certificado antes de ir al tránsito.",
        "baja",
        "pendiente",
        30,
        "personal",
    ),
    (
        "Salir a trotar 3 veces esta semana",
        "Rutina de 30 minutos en el parque, lunes, miércoles y viernes.",
        "baja",
        "en_progreso",
        None,
        "personal",
    ),
    (
        "Comprar regalo de cumpleaños de mamá",
        "Idea: un libro de cocina y flores; presupuesto de 120.000 pesos.",
        "media",
        "completada",
        -6,
        "personal",
    ),
]


# Checklist de algunas tareas: (texto del paso, ¿hecho?). Así la demo muestra
# barras de progreso en distintos niveles de avance.
CHECKLISTS = {
    "Preparar diapositivas de la sustentación": [
        ("Diagrama de arquitectura", True),
        ("Capturas del pipeline y de GHCR", True),
        ("Diapositiva de DevSecOps", True),
        ("Notas del orador", False),
        ("Exportar a PDF", False),
    ],
    "Ensayar la demo con José Luis": [
        ("Levantar el stack con docker compose up", True),
        ("Simular incidente con /demo/error", False),
        ("Mostrar logs en Grafana (Loki)", False),
    ],
    "Revisar hallazgos de Trivy en la imagen": [
        ("Leer el reporte SARIF en Security", True),
        ("Actualizar la imagen base", False),
    ],
    "Configurar alerta de tasa de errores en Grafana": [
        ("Definir la consulta PromQL", True),
        ("Probar con tráfico de errores", True),
        ("Provisionar la regla en YAML", True),
    ],
}


def tareas_de_ejemplo(hoy=None):
    """Construye los objetos Task de ejemplo (sin guardarlos)."""
    hoy = hoy or date.today()
    return [
        Task(
            titulo=titulo,
            descripcion=descripcion,
            prioridad=prioridad,
            estado=estado,
            fecha_limite=hoy + timedelta(days=dias) if dias is not None else None,
            categoria=categoria,
        )
        for titulo, descripcion, prioridad, estado, dias, categoria in TAREAS_EJEMPLO
    ]


def cargar_semilla(reiniciar=False, hoy=None):
    """Guarda las tareas de ejemplo. Con ``reiniciar`` borra antes todas las tareas.

    Devuelve la cantidad de tareas creadas.
    """
    if reiniciar:
        # Borrado masivo: primero las tablas hijas (el borrado en bloque no aplica
        # el "cascade" del ORM y SQLite no siempre aplica el de la base de datos).
        Subtarea.query.delete()
        Cambio.query.delete()
        borradas = Task.query.delete()
        log.warning("Semilla: se eliminaron %s tareas existentes", borradas)
    tareas = tareas_de_ejemplo(hoy)
    for tarea in tareas:
        for texto, hecha in CHECKLISTS.get(tarea.titulo, []):
            tarea.subtareas.append(Subtarea(texto=texto, hecha=hecha))
        registrar(tarea, "creada", "Tarea de ejemplo (flask semilla)")
    db.session.add_all(tareas)
    db.session.commit()
    log.info("Semilla: %s tareas de ejemplo creadas", len(tareas))
    return len(tareas)


@click.command("semilla")
@click.option("--reiniciar", is_flag=True, help="Borra todas las tareas antes de cargar.")
def comando_semilla(reiniciar):
    """Carga tareas de ejemplo realistas para la demo."""
    creadas = cargar_semilla(reiniciar=reiniciar)
    click.echo(f"{creadas} tareas de ejemplo cargadas.")
