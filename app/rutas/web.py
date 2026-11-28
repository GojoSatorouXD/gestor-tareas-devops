"""Vistas web (HTML con Jinja) para gestionar tareas desde el navegador."""

import logging
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..consultas import (
    calcular_estadisticas,
    categorias_existentes,
    filtrar_tareas,
    filtros_desde_args,
)
from ..extensions import db
from ..metricas import registrar_cambio_estado, registrar_creacion, registrar_eliminacion
from ..models import ESTADOS, ETIQUETAS_ESTADO, PRIORIDADES, Task
from ..validacion import validar_tarea

bp = Blueprint("web", __name__)
log = logging.getLogger("gestor")

CAMPOS = ("titulo", "descripcion", "prioridad", "estado", "fecha_limite", "categoria")


@bp.app_context_processor
def datos_comunes():
    """Variables disponibles en todas las plantillas."""
    return {
        "estados": ESTADOS,
        "prioridades": PRIORIDADES,
        "etiquetas_estado": ETIQUETAS_ESTADO,
    }


def _datos_formulario():
    return {campo: request.form.get(campo, "") for campo in CAMPOS}


@bp.get("/")
def inicio():
    filtros = filtros_desde_args(request.args)
    return render_template(
        "lista.html",
        tareas=filtrar_tareas(**filtros),
        filtros=filtros,
        categorias=categorias_existentes(),
        hoy=date.today(),
    )


@bp.route("/tareas/nueva", methods=["GET", "POST"])
def nueva():
    datos, errores = {}, {}
    if request.method == "POST":
        datos = _datos_formulario()
        limpios, errores = validar_tarea(datos)
        if not errores:
            tarea = Task(**limpios)
            db.session.add(tarea)
            db.session.commit()
            registrar_creacion()
            log.info("Tarea creada id=%s titulo=%r (web)", tarea.id, tarea.titulo)
            flash(f"Tarea «{tarea.titulo}» creada.", "exito")
            return redirect(url_for("web.inicio"))
        flash("Revisa los campos marcados.", "error")

    codigo = 400 if errores else 200
    return render_template(
        "formulario.html",
        tarea=None,
        datos=datos,
        errores=errores,
        categorias=categorias_existentes(),
    ), codigo


@bp.route("/tareas/<int:tarea_id>/editar", methods=["GET", "POST"])
def editar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    errores = {}
    if request.method == "POST":
        datos = _datos_formulario()
        limpios, errores = validar_tarea(datos)
        if not errores:
            estado_anterior = tarea.estado
            for campo, valor in limpios.items():
                setattr(tarea, campo, valor)
            db.session.commit()
            registrar_cambio_estado(estado_anterior, tarea.estado)
            log.info("Tarea actualizada id=%s (web)", tarea.id)
            flash("Cambios guardados.", "exito")
            return redirect(url_for("web.inicio"))
        flash("Revisa los campos marcados.", "error")
    else:
        datos = tarea.to_dict()

    codigo = 400 if errores else 200
    return render_template(
        "formulario.html",
        tarea=tarea,
        datos=datos,
        errores=errores,
        categorias=categorias_existentes(),
    ), codigo


@bp.post("/tareas/<int:tarea_id>/completar")
def completar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    estado_anterior = tarea.estado
    tarea.estado = "completada"
    db.session.commit()
    registrar_cambio_estado(estado_anterior, tarea.estado)
    log.info("Tarea completada id=%s (web)", tarea.id)
    flash(f"Tarea «{tarea.titulo}» completada.", "exito")
    # Se redirige a una ruta interna fija (no a request.referrer) para evitar
    # redirecciones abiertas, un hallazgo típico de CodeQL.
    return redirect(url_for("web.inicio"))


@bp.post("/tareas/<int:tarea_id>/eliminar")
def eliminar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    db.session.delete(tarea)
    db.session.commit()
    registrar_eliminacion()
    log.info("Tarea eliminada id=%s (web)", tarea_id)
    flash("Tarea eliminada.", "info")
    return redirect(url_for("web.inicio"))


@bp.get("/estadisticas")
def estadisticas():
    return render_template("estadisticas.html", stats=calcular_estadisticas())
