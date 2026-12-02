"""Historial de cambios de cada tarea.

Cada vez que una tarea se crea, se edita, cambia de estado o se modifica su
checklist se guarda una fila en la tabla ``cambios``. La vista de detalle la
muestra como una línea de tiempo y la API la expone en
``GET /api/tasks/<id>/historial``.

El registro se agrega a la MISMA transacción que el cambio: si el cambio
falla, tampoco queda la entrada en el historial.
"""

from .extensions import db
from .formato import fecha_corta
from .models import ETIQUETAS_ESTADO, Cambio

# Campos de la tarea que se comparan para describir una edición.
CAMPOS = ("titulo", "descripcion", "prioridad", "estado", "fecha_limite", "categoria")
NOMBRES_CAMPO = {
    "titulo": "título",
    "descripcion": "descripción",
    "prioridad": "prioridad",
    "estado": "estado",
    "fecha_limite": "fecha límite",
    "categoria": "categoría",
}
MAX_DETALLE = 255


def instantanea(tarea):
    """Copia de los valores actuales de la tarea (para comparar antes y después)."""
    return {campo: getattr(tarea, campo) for campo in CAMPOS}


def _legible(campo, valor):
    if valor in (None, ""):
        return "—"
    if campo == "estado":
        return ETIQUETAS_ESTADO.get(valor, valor)
    if campo == "fecha_limite":
        return fecha_corta(valor)
    return str(valor)


def describir_cambios(antes, despues):
    """Texto con los campos que cambiaron: 'prioridad: media → alta; estado: …'.

    La descripción puede ser larga, por eso solo se indica que se modificó.
    Devuelve "" si no cambió nada.
    """
    partes = []
    for campo in CAMPOS:
        if antes.get(campo) == despues.get(campo):
            continue
        nombre = NOMBRES_CAMPO[campo]
        if campo == "descripcion":
            partes.append(f"{nombre} modificada")
        else:
            partes.append(
                f"{nombre}: {_legible(campo, antes.get(campo))} → "
                f"{_legible(campo, despues.get(campo))}"
            )
    return "; ".join(partes)


def registrar(tarea, accion, detalle=""):
    """Agrega una entrada al historial (se guarda con el próximo commit)."""
    if len(detalle) > MAX_DETALLE:
        detalle = detalle[: MAX_DETALLE - 1] + "…"
    cambio = Cambio(tarea=tarea, accion=accion, detalle=detalle)
    db.session.add(cambio)
    return cambio


def registrar_edicion(tarea, antes):
    """Registra una edición solo si algún campo cambió. Devuelve True si registró."""
    detalle = describir_cambios(antes, instantanea(tarea))
    if not detalle:
        return False
    accion = "estado" if set(_campos_cambiados(antes, tarea)) == {"estado"} else "editada"
    registrar(tarea, accion, detalle)
    return True


def _campos_cambiados(antes, tarea):
    return [campo for campo in CAMPOS if antes.get(campo) != getattr(tarea, campo)]
