"""Consultas reutilizables: filtros, búsqueda, vencidas y estadísticas.

La API REST y las vistas web llaman a estas mismas funciones, así ambas
devuelven exactamente los mismos resultados.
"""

from datetime import date

from sqlalchemy import func, or_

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


def filtrar_tareas(
    estado=None, prioridad=None, categoria=None, texto=None, solo_vencidas=False, hoy=None
):
    """Devuelve las tareas que cumplen todos los filtros indicados.

    Orden: primero las que tienen fecha límite (la más próxima arriba) y luego
    las demás, de la más reciente a la más antigua.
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

    return consulta.order_by(
        Task.fecha_limite.is_(None), Task.fecha_limite, Task.creada_en.desc(), Task.id.desc()
    ).all()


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
