"""API REST JSON para gestionar tareas.

| Método | Ruta              | Acción                      |
|--------|-------------------|-----------------------------|
| GET    | /api/tasks        | Listar tareas               |
| POST   | /api/tasks        | Crear tarea                 |
| GET    | /api/tasks/<id>   | Consultar una tarea         |
| PUT    | /api/tasks/<id>   | Actualizar (total/parcial)  |
| PATCH  | /api/tasks/<id>   | Actualizar parcialmente     |
| DELETE | /api/tasks/<id>   | Eliminar tarea              |
"""

import logging

from flask import Blueprint, jsonify, request

from ..extensions import db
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
    tareas = Task.query.order_by(Task.creada_en.desc(), Task.id.desc()).all()
    return jsonify([t.to_dict() for t in tareas])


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

    for campo, valor in limpios.items():
        setattr(tarea, campo, valor)
    db.session.commit()
    log.info("Tarea actualizada id=%s campos=%s (API)", tarea.id, sorted(limpios))
    return jsonify(tarea.to_dict())


@bp.delete("/<int:tarea_id>")
def eliminar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    db.session.delete(tarea)
    db.session.commit()
    log.info("Tarea eliminada id=%s (API)", tarea_id)
    return "", 204
