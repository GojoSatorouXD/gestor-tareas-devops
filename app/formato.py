"""Formato de fechas para las vistas web (filtros de Jinja).

Se hace en Python y no con ``strftime("%b")`` porque el nombre del mes depende
del "locale" del sistema operativo: en el contenedor Docker saldría en inglés.
"""

from datetime import UTC, date

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
DIAS_URGENTE = 2


def fecha_corta(fecha):
    """date(2026, 12, 3) -> '3 dic 2026'."""
    if not fecha:
        return ""
    return f"{fecha.day} {MESES[fecha.month - 1]} {fecha.year}"


def fecha_hora(momento):
    """Fecha y hora en la zona horaria local del servidor: '3 dic 2026 · 10:15'.

    En la BD se guarda en UTC; en Docker la zona local la define la variable TZ
    (America/Bogota). SQLite devuelve fechas sin zona: se asume que son UTC.
    """
    if not momento:
        return ""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    local = momento.astimezone()
    return f"{fecha_corta(local.date())} · {local:%H:%M}"


def fecha_relativa(fecha, hoy=None):
    """Distancia a hoy en palabras: 'Hoy', 'Mañana', 'En 5 días', 'Hace 2 días'."""
    if not fecha:
        return ""
    dias = (fecha - (hoy or date.today())).days
    if dias == 0:
        return "Hoy"
    if dias == 1:
        return "Mañana"
    if dias == -1:
        return "Ayer"
    if dias > 0:
        return f"En {dias} días"
    return f"Hace {-dias} días"


def urgencia(tarea, hoy=None):
    """Clase CSS según lo cerca que está la fecha límite: 'atrasada', 'urgente' o ''."""
    if not tarea.fecha_limite or tarea.estado == "completada":
        return ""
    dias = (tarea.fecha_limite - (hoy or date.today())).days
    if dias < 0:
        return "atrasada"
    if dias <= DIAS_URGENTE:
        return "urgente"
    return ""


def registrar_filtros(app):
    app.add_template_filter(fecha_corta)
    app.add_template_filter(fecha_relativa)
    app.add_template_filter(fecha_hora)
    app.add_template_global(urgencia)
