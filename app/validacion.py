"""Validación de los datos de una tarea.

La usan tanto la API REST como los formularios web, así las reglas viven en un
solo lugar y se prueban una sola vez.
"""

from datetime import date

from .models import ESTADOS, PRIORIDADES

MAX_TITULO = 120
MAX_CATEGORIA = 50
MAX_SUBTAREA = 200


def validar_tarea(datos, parcial=False):
    """Valida y normaliza los datos de una tarea.

    - ``datos``: diccionario recibido (JSON o formulario).
    - ``parcial``: True en actualizaciones, donde los campos son opcionales.

    Devuelve ``(limpios, errores)``. Si ``errores`` no está vacío, no se debe guardar nada.
    """
    limpios, errores = {}, {}

    if "titulo" in datos or not parcial:
        titulo = str(datos.get("titulo") or "").strip()
        if not titulo:
            errores["titulo"] = "El título es obligatorio."
        elif len(titulo) > MAX_TITULO:
            errores["titulo"] = f"El título no puede superar {MAX_TITULO} caracteres."
        else:
            limpios["titulo"] = titulo

    if "descripcion" in datos:
        limpios["descripcion"] = str(datos.get("descripcion") or "").strip()

    if "prioridad" in datos:
        prioridad = str(datos.get("prioridad") or "").strip().lower()
        if prioridad not in PRIORIDADES:
            errores["prioridad"] = f"Prioridad inválida. Use: {', '.join(PRIORIDADES)}."
        else:
            limpios["prioridad"] = prioridad

    if "estado" in datos:
        estado = str(datos.get("estado") or "").strip().lower().replace(" ", "_")
        if estado not in ESTADOS:
            errores["estado"] = f"Estado inválido. Use: {', '.join(ESTADOS)}."
        else:
            limpios["estado"] = estado

    if "fecha_limite" in datos:
        valor = datos.get("fecha_limite")
        if valor in (None, ""):
            limpios["fecha_limite"] = None
        else:
            try:
                limpios["fecha_limite"] = date.fromisoformat(str(valor))
            except ValueError:
                errores["fecha_limite"] = "Fecha inválida. Use el formato AAAA-MM-DD."

    if "categoria" in datos:
        categoria = str(datos.get("categoria") or "").strip().lower()
        if len(categoria) > MAX_CATEGORIA:
            errores["categoria"] = f"La categoría no puede superar {MAX_CATEGORIA} caracteres."
        else:
            limpios["categoria"] = categoria or None

    return limpios, errores


def validar_subtarea(texto):
    """Valida el texto de un paso del checklist. Devuelve ``(texto_limpio, error)``."""
    texto = str(texto or "").strip()
    if not texto:
        return None, "El paso del checklist no puede estar vacío."
    if len(texto) > MAX_SUBTAREA:
        return None, f"El paso no puede superar {MAX_SUBTAREA} caracteres."
    return texto, None
