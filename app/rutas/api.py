"""API REST JSON para gestionar tareas.

| Método | Ruta              | Acción                      |
|--------|-------------------|-----------------------------|
| GET    | /api/tasks        | Listar tareas (con filtros) |
| GET    | /api/tasks/estadisticas | Estadísticas          |
| POST   | /api/tasks        | Crear tarea                 |
| GET    | /api/tasks/<id>   | Consultar una tarea         |
| PUT    | /api/tasks/<id>   | Actualizar (total/parcial)  |
| PATCH  | /api/tasks/<id>   | Actualizar parcialmente     |
| DELETE | /api/tasks/<id>   | Eliminar tarea              |
"""

import logging

from flask import Blueprint, jsonify, request

from ..consultas import calcular_estadisticas, filtrar_tareas, filtros_desde_args
from ..extensions import db
from ..metricas import registrar_cambio_estado, registrar_creacion, registrar_eliminacion
from ..models import Task
from ..validacion import validar_tarea

bp = Blueprint("api", __name__, url_prefix="/api/tasks")
log = logging.getLogger("gestor")


def _json_del_body():
    """Devuelve el body como diccionario o None si no es JSON válido."""
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else None


@bp.get("")
def listar():
    """Lista tareas. Filtros opcionales: ?estado= &prioridad= &categoria= &q= &vencidas=true"""
    tareas = filtrar_tareas(**filtros_desde_args(request.args))
    return jsonify([t.to_dict() for t in tareas])


@bp.get("/estadisticas")
def estadisticas():
    return jsonify(calcular_estadisticas())


@bp.post("")
def crear():
    datos = _json_del_body()
    if datos is None:
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    limpios, errores = validar_tarea(datos)
    if errores:
        return jsonify(error="Datos inválidos", detalles=errores), 400

    tarea = Task(**limpios)
    db.session.add(tarea)
    db.session.commit()
    registrar_creacion()
    log.info("Tarea creada id=%s titulo=%r (API)", tarea.id, tarea.titulo)
    return jsonify(tarea.to_dict()), 201


@bp.get("/<int:tarea_id>")
def obtener(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    return jsonify(tarea.to_dict())


@bp.route("/<int:tarea_id>", methods=["PUT", "PATCH"])
def actualizar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    datos = _json_del_body()
    if datos is None:
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    limpios, errores = validar_tarea(datos, parcial=True)
    if errores:
        return jsonify(error="Datos inválidos", detalles=errores), 400

    estado_anterior = tarea.estado
    for campo, valor in limpios.items():
        setattr(tarea, campo, valor)
    db.session.commit()
    registrar_cambio_estado(estado_anterior, tarea.estado)
    log.info("Tarea actualizada id=%s campos=%s (API)", tarea.id, sorted(limpios))
    return jsonify(tarea.to_dict())


@bp.delete("/<int:tarea_id>")
def eliminar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    db.session.delete(tarea)
    db.session.commit()
    registrar_eliminacion()
    log.info("Tarea eliminada id=%s (API)", tarea_id)
    return "", 204
