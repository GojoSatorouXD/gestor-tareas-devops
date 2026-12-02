"""Consultas reutilizables: filtros, búsqueda, vencidas y estadísticas.

La API REST y las vistas web llaman a estas mismas funciones, así ambas
devuelven exactamente los mismos resultados.
"""

import math
from datetime import date

from sqlalchemy import case, func, or_

from .extensions import db
from .models import ESTADOS, PRIORIDADES, Task


def filtros_desde_args(args):
    """Lee los filtros de la query string (?estado=...&q=...) ignorando valores inválidos."""
    estado = (args.get("estado") or "").strip().lower()
    prioridad = (args.get("prioridad") or "").strip().lower()
    return {
        "estado": estado if estado in ESTADOS else None,
        "prioridad": prioridad if prioridad in PRIORIDADES else None,
        "categoria": (args.get("categoria") or "").strip().lower() or None,
        "texto": (args.get("q") or "").strip() or None,
        "solo_vencidas": (args.get("vencidas") or "").lower() in ("1", "true", "si", "on"),
    }


# Columnas por las que se puede ordenar la lista (?orden=...&dir=asc|desc).
# Prioridad y estado se ordenan por su "peso" y no alfabéticamente.
COLUMNAS_ORDEN = {
    "titulo": func.lower(Task.titulo),
    "categoria": Task.categoria,
    "prioridad": case({"baja": 1, "media": 2, "alta": 3}, value=Task.prioridad, else_=0),
    "estado": case({"pendiente": 1, "en_progreso": 2, "completada": 3}, value=Task.estado, else_=0),
    "fecha": Task.fecha_limite,
    "creada": Task.creada_en,
}
DIRECCIONES = ("asc", "desc")
TAMANOS_PAGINA = (10, 25, 50)


def orden_desde_args(args):
    """Lee ?orden= y ?dir= de la URL. Valores desconocidos = orden por defecto."""
    orden = (args.get("orden") or "").strip().lower()
    direccion = (args.get("dir") or "").strip().lower()
    return (
        orden if orden in COLUMNAS_ORDEN else None,
        direccion if direccion in DIRECCIONES else "asc",
    )


def filtrar_tareas(
    estado=None,
    prioridad=None,
    categoria=None,
    texto=None,
    solo_vencidas=False,
    hoy=None,
    orden=None,
    direccion="asc",
):
    """Devuelve las tareas que cumplen todos los filtros indicados.

    Orden por defecto: primero las que tienen fecha límite (la más próxima
    arriba) y luego las demás, de la más reciente a la más antigua. Con
    ``orden`` se ordena por esa columna; los valores vacíos siempre van al final.
    """
    hoy = hoy or date.today()
    consulta = Task.query

    if estado:
        consulta = consulta.filter(Task.estado == estado)
    if prioridad:
        consulta = consulta.filter(Task.prioridad == prioridad)
    if categoria:
        consulta = consulta.filter(Task.categoria == categoria)
    if texto:
        patron = f"%{texto}%"
        consulta = consulta.filter(or_(Task.titulo.ilike(patron), Task.descripcion.ilike(patron)))
    if solo_vencidas:
        consulta = consulta.filter(Task.fecha_limite < hoy, Task.estado != "completada")

    if orden in COLUMNAS_ORDEN:
        columna = COLUMNAS_ORDEN[orden]
        criterio = columna.desc() if direccion == "desc" else columna.asc()
        return consulta.order_by(columna.is_(None), criterio, Task.id).all()

    return consulta.order_by(
        Task.fecha_limite.is_(None), Task.fecha_limite, Task.creada_en.desc(), Task.id.desc()
    ).all()


def _entero(valor, por_defecto):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


def paginar(elementos, pagina=1, por_pagina=10):
    """Divide una lista en páginas.

    Se pagina en Python (y no en SQL) porque la misma lista filtrada se usa
    para la vista Kanban y para exportar; con cientos de tareas es suficiente.
    Una página fuera de rango se ajusta a la primera o la última.
    """
    por_pagina = _entero(por_pagina, TAMANOS_PAGINA[0])
    if por_pagina not in TAMANOS_PAGINA:
        por_pagina = TAMANOS_PAGINA[0]
    total = len(elementos)
    paginas = max(1, math.ceil(total / por_pagina))
    pagina = min(max(1, _entero(pagina, 1)), paginas)
    inicio = (pagina - 1) * por_pagina
    return {
        "elementos": elementos[inicio : inicio + por_pagina],
        "pagina": pagina,
        "paginas": paginas,
        "por_pagina": por_pagina,
        "total": total,
        "desde": inicio + 1 if total else 0,
        "hasta": min(inicio + por_pagina, total),
        "anterior": pagina - 1 if pagina > 1 else None,
        "siguiente": pagina + 1 if pagina < paginas else None,
    }


def contar_vencidas(hoy=None):
    hoy = hoy or date.today()
    return Task.query.filter(Task.fecha_limite < hoy, Task.estado != "completada").count()


def categorias_existentes():
    """Lista de categorías usadas, para el selector de filtros."""
    filas = (
        db.session.query(Task.categoria)
        .filter(Task.categoria.isnot(None))
        .distinct()
        .order_by(Task.categoria)
    )
    return [fila[0] for fila in filas]


def _conteo_por(columna):
    filas = db.session.query(columna, func.count(Task.id)).group_by(columna).all()
    return dict(filas)


def calcular_estadisticas(hoy=None):
    """Totales por estado, prioridad y categoría, % completadas y vencidas."""
    total = Task.query.count()
    por_estado_bd = _conteo_por(Task.estado)
    por_prioridad_bd = _conteo_por(Task.prioridad)
    completadas = por_estado_bd.get("completada", 0)

    return {
        "total": total,
        "por_estado": {e: por_estado_bd.get(e, 0) for e in ESTADOS},
        "por_prioridad": {p: por_prioridad_bd.get(p, 0) for p in PRIORIDADES},
        "por_categoria": {
            (categoria or "sin categoría"): cantidad
            for categoria, cantidad in _conteo_por(Task.categoria).items()
        },
        "vencidas": contar_vencidas(hoy),
        "porcentaje_completadas": round(completadas * 100 / total, 1) if total else 0.0,
    }


def _sin_completar():
    return Task.query.filter(Task.estado != "completada")


def proximas_a_vencer(limite=5, hoy=None):
    """Tareas sin completar cuya fecha límite es hoy o posterior (la más cercana primero)."""
    hoy = hoy or date.today()
    return (
        _sin_completar()
        .filter(Task.fecha_limite >= hoy)
        .order_by(Task.fecha_limite, Task.id)
        .limit(limite)
        .all()
    )


def tareas_vencidas(limite=5, hoy=None):
    """Tareas vencidas, empezando por la más atrasada."""
    hoy = hoy or date.today()
    return (
        _sin_completar()
        .filter(Task.fecha_limite < hoy)
        .order_by(Task.fecha_limite, Task.id)
        .limit(limite)
        .all()
    )


def actividad_reciente(limite=5):
    """Últimas tareas creadas o modificadas."""
    return Task.query.order_by(Task.actualizada_en.desc(), Task.id.desc()).limit(limite).all()
