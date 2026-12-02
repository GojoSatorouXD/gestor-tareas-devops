"""Exportación de tareas a CSV y Excel (.xlsx).

Se exporta la MISMA lista que se ve en pantalla: con los filtros, la búsqueda
y el orden aplicados (pero sin paginar: se descargan todas las páginas).

Seguridad: un texto que empieza por = + - @ podría ejecutarse como fórmula al
abrir el archivo en Excel ("CSV/formula injection", OWASP). Por eso esos
valores se guardan con un apóstrofo delante y se muestran como texto.
"""

import csv
import io
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import ETIQUETAS_ESTADO

FORMATOS = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
ENCABEZADOS = (
    "ID",
    "Título",
    "Descripción",
    "Prioridad",
    "Estado",
    "Fecha límite",
    "Categoría",
    "Vencida",
    "Checklist",
    "Creada",
)
ANCHOS = (6, 40, 60, 11, 14, 14, 16, 10, 11, 18)
INICIO_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def neutralizar_formula(valor):
    """'=1+1' -> "'=1+1": el texto se muestra tal cual y no se ejecuta como fórmula."""
    if isinstance(valor, str) and valor.startswith(INICIO_FORMULA):
        return "'" + valor
    return valor


def fila(tarea, hoy=None):
    """Valores de una tarea en el orden de ENCABEZADOS (tipos nativos: fechas como date)."""
    progreso = tarea.progreso
    return (
        tarea.id,
        neutralizar_formula(tarea.titulo),
        neutralizar_formula(tarea.descripcion or ""),
        tarea.prioridad.capitalize(),
        ETIQUETAS_ESTADO.get(tarea.estado, tarea.estado),
        tarea.fecha_limite,
        neutralizar_formula(tarea.categoria or ""),
        "Sí" if tarea.esta_vencida(hoy) else "No",
        f"{progreso['hechas']}/{progreso['total']}" if progreso["total"] else "",
        tarea.creada_en.replace(tzinfo=None) if tarea.creada_en else None,
    )


def _texto_csv(valor):
    """Fechas en formato ISO (2026-12-03 y 2026-12-03 10:15) y None como vacío."""
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ", timespec="minutes")
    if isinstance(valor, date):
        return valor.isoformat()
    return valor


def a_csv(tareas, hoy=None):
    """CSV en UTF-8 con BOM (para que Excel muestre bien las tildes y la ñ)."""
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\r\n")
    escritor.writerow(ENCABEZADOS)
    for tarea in tareas:
        escritor.writerow(_texto_csv(valor) for valor in fila(tarea, hoy))
    return ("﻿" + salida.getvalue()).encode("utf-8")


def a_excel(tareas, filtros_texto="", hoy=None):
    """Libro .xlsx con la hoja "Tareas" (con autofiltro) y una hoja "Resumen"."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Tareas"
    hoja.append(ENCABEZADOS)
    for tarea in tareas:
        hoja.append(fila(tarea, hoy))

    # Encabezado con estilo, fila fija al hacer scroll y filtros de Excel.
    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="4F46E5")
        celda.alignment = Alignment(vertical="center")
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions
    for indice, ancho in enumerate(ANCHOS, start=1):
        hoja.column_dimensions[get_column_letter(indice)].width = ancho
    for celda in hoja["F"][1:]:
        celda.number_format = "yyyy-mm-dd"
    for celda in hoja["J"][1:]:
        celda.number_format = "yyyy-mm-dd hh:mm"

    resumen = libro.create_sheet("Resumen")
    resumen.append(("Gestor de Tareas — exportación",))
    resumen["A1"].font = Font(bold=True, size=14)
    resumen.append(("Generado el", (hoy or date.today()).isoformat()))
    resumen.append(("Tareas exportadas", len(tareas)))
    resumen.append(("Filtros aplicados", neutralizar_formula(filtros_texto) or "ninguno"))
    resumen.column_dimensions["A"].width = 22
    resumen.column_dimensions["B"].width = 60

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def describir_filtros(filtros, orden=None, direccion="asc"):
    """Texto legible de los filtros, por ejemplo: 'estado=pendiente, q="informe"'."""
    partes = []
    for clave, valor in filtros.items():
        if not valor:
            continue
        if clave == "texto":
            partes.append(f'búsqueda="{valor}"')
        elif clave == "solo_vencidas":
            partes.append("solo vencidas")
        else:
            partes.append(f"{clave}={valor}")
    if orden:
        partes.append(f"orden={orden} {direccion}")
    return ", ".join(partes)
