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
| GET    | /api/tasks/<id>/subtareas        | Checklist y progreso |
| POST   | /api/tasks/<id>/subtareas        | Agregar un paso      |
| PATCH  | /api/tasks/<id>/subtareas/<sid>  | Editar texto o "hecha" |
| DELETE | /api/tasks/<id>/subtareas/<sid>  | Eliminar un paso     |
| GET    | /api/tasks/<id>/historial        | Historial de cambios |

El listado acepta también ?orden=titulo|categoria|prioridad|estado|fecha|creada y ?dir=asc|desc.
La representación de una tarea (to_dict) NO cambió: las subtareas tienen su propio
recurso para no romper a los clientes existentes de la API.
"""

import logging

from flask import Blueprint, abort, jsonify, request

from ..consultas import calcular_estadisticas, filtrar_tareas, filtros_desde_args, orden_desde_args
from ..extensions import db
from ..historial import instantanea, registrar, registrar_edicion
from ..metricas import registrar_cambio_estado, registrar_creacion, registrar_eliminacion
from ..models import Subtarea, Task
from ..validacion import validar_subtarea, validar_tarea

bp = Blueprint("api", __name__, url_prefix="/api/tasks")
log = logging.getLogger("gestor")


def _json_del_body():
    """Devuelve el body como diccionario o None si no es JSON válido."""
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else None


@bp.get("")
def listar():
    """Lista tareas. Filtros opcionales: ?estado= &prioridad= &categoria= &q= &vencidas=true"""
    orden, direccion = orden_desde_args(request.args)
    tareas = filtrar_tareas(**filtros_desde_args(request.args), orden=orden, direccion=direccion)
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
    registrar(tarea, "creada", "Tarea creada desde la API")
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

    antes = instantanea(tarea)
    for campo, valor in limpios.items():
        setattr(tarea, campo, valor)
    registrar_edicion(tarea, antes)
    db.session.commit()
    registrar_cambio_estado(antes["estado"], tarea.estado)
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


# --- Subtareas (checklist) e historial ---------------------------------------


def _checklist(tarea):
    return {"progreso": tarea.progreso, "subtareas": [s.to_dict() for s in tarea.subtareas]}


def _subtarea_de(tarea, subtarea_id):
    subtarea = db.session.get(Subtarea, subtarea_id)
    if subtarea is None or subtarea.tarea_id != tarea.id:
        abort(404)
    return subtarea


@bp.get("/<int:tarea_id>/subtareas")
def listar_subtareas(tarea_id):
    return jsonify(_checklist(db.get_or_404(Task, tarea_id)))


@bp.post("/<int:tarea_id>/subtareas")
def crear_subtarea(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    datos = _json_del_body()
    if datos is None:
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400
    texto, error = validar_subtarea(datos.get("texto"))
    if error:
        return jsonify(error="Datos inválidos", detalles={"texto": error}), 400
    subtarea = Subtarea(texto=texto, hecha=bool(datos.get("hecha", False)))
    tarea.subtareas.append(subtarea)
    registrar(tarea, "subtarea", f"Paso agregado: «{texto}»")
    db.session.commit()
    log.info("Subtarea creada id=%s en tarea id=%s (API)", subtarea.id, tarea.id)
    return jsonify(subtarea.to_dict()), 201


@bp.patch("/<int:tarea_id>/subtareas/<int:subtarea_id>")
def actualizar_subtarea(tarea_id, subtarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    subtarea = _subtarea_de(tarea, subtarea_id)
    datos = _json_del_body()
    if datos is None:
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400
    if "texto" in datos:
        texto, error = validar_subtarea(datos.get("texto"))
        if error:
            return jsonify(error="Datos inválidos", detalles={"texto": error}), 400
        subtarea.texto = texto
    if "hecha" in datos:
        if not isinstance(datos["hecha"], bool):
            return jsonify(
                error="Datos inválidos", detalles={"hecha": "Debe ser true o false."}
            ), 400
        if datos["hecha"] != subtarea.hecha:
            subtarea.hecha = datos["hecha"]
            accion = "completado" if subtarea.hecha else "desmarcado"
            registrar(tarea, "subtarea", f"Paso {accion}: «{subtarea.texto}»")
    db.session.commit()
    return jsonify(subtarea.to_dict())


@bp.delete("/<int:tarea_id>/subtareas/<int:subtarea_id>")
def eliminar_subtarea(tarea_id, subtarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    subtarea = _subtarea_de(tarea, subtarea_id)
    registrar(tarea, "subtarea", f"Paso eliminado: «{subtarea.texto}»")
    tarea.subtareas.remove(subtarea)
    db.session.commit()
    return "", 204


@bp.get("/<int:tarea_id>/historial")
def historial(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    return jsonify([c.to_dict() for c in tarea.cambios])
