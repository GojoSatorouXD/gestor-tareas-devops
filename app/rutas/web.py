"""Vistas web (HTML con Jinja) para gestionar tareas desde el navegador.

| Ruta                          | Vista                                         |
|-------------------------------|-----------------------------------------------|
| GET  /                        | Tablero: resumen, próximas a vencer, vencidas |
| GET  /tareas                  | Lista en tabla o Kanban (?vista=kanban)       |
| GET/POST /tareas/nueva        | Formulario de creación                        |
| GET/POST /tareas/<id>/editar  | Formulario de edición                         |
| POST /tareas/<id>/completar   | Marca como completada                         |
| POST /tareas/<id>/reabrir     | Vuelve a pendiente una tarea completada       |
| POST /tareas/<id>/estado      | Cambia el estado (arrastrar en el Kanban)     |
| POST /tareas/<id>/eliminar    | Elimina (con modal de confirmación)           |
| GET  /estadisticas            | Gráficos por estado, prioridad y categoría    |
| GET  /tareas/exportar.<fmt>   | Descarga CSV o Excel con los filtros actuales |
"""

import logging
from datetime import date

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from ..consultas import (
    actividad_reciente,
    calcular_estadisticas,
    categorias_existentes,
    filtrar_tareas,
    filtros_desde_args,
    orden_desde_args,
    proximas_a_vencer,
    tareas_vencidas,
)
from ..exportar import FORMATOS, a_csv, a_excel, describir_filtros
from ..extensions import db
from ..metricas import registrar_cambio_estado, registrar_creacion, registrar_eliminacion
from ..models import ESTADOS, ETIQUETAS_ESTADO, PRIORIDADES, Task
from ..validacion import MAX_CATEGORIA, MAX_TITULO, validar_tarea

bp = Blueprint("web", __name__)
log = logging.getLogger("gestor")

CAMPOS = ("titulo", "descripcion", "prioridad", "estado", "fecha_limite", "categoria")
VISTAS = ("tabla", "kanban")
# Categorías sugeridas en el formulario (además de las que ya existen en la BD).
CATEGORIAS_SUGERIDAS = ("universidad", "trabajo", "personal", "devops")


@bp.app_context_processor
def datos_comunes():
    """Variables disponibles en todas las plantillas."""
    return {
        "estados": ESTADOS,
        "prioridades": PRIORIDADES,
        "etiquetas_estado": ETIQUETAS_ESTADO,
        "grafana_url": current_app.config.get("GRAFANA_URL"),
        "prometheus_url": current_app.config.get("PROMETHEUS_URL"),
    }


def _datos_formulario():
    return {campo: request.form.get(campo, "") for campo in CAMPOS}


def _vista(valor):
    """Solo acepta vistas conocidas; cualquier otro valor usa la tabla."""
    return valor if valor in VISTAS else "tabla"


def _volver():
    """Destino después de una acción.

    Se arma con url_for a partir de valores de una lista blanca (no se usa
    request.referrer ni una URL enviada por el usuario): así no hay
    redirecciones abiertas, un hallazgo típico de CodeQL.
    """
    if request.form.get("origen") == "tablero":
        return redirect(url_for("web.tablero"))
    vista = _vista(request.form.get("vista"))
    if vista == "kanban":
        return redirect(url_for("web.tareas", vista="kanban"))
    return redirect(url_for("web.tareas"))


def _render_formulario(tarea, datos, errores):
    sugeridas = sorted(set(CATEGORIAS_SUGERIDAS) | set(categorias_existentes()))
    codigo = 400 if errores else 200
    return render_template(
        "formulario.html",
        tarea=tarea,
        datos=datos,
        errores=errores,
        categorias=sugeridas,
        max_titulo=MAX_TITULO,
        max_categoria=MAX_CATEGORIA,
    ), codigo


@bp.get("/")
def tablero():
    hoy = date.today()
    return render_template(
        "tablero.html",
        stats=calcular_estadisticas(hoy),
        proximas=proximas_a_vencer(limite=6, hoy=hoy),
        vencidas=tareas_vencidas(limite=5, hoy=hoy),
        recientes=actividad_reciente(limite=5),
        hoy=hoy,
    )


@bp.get("/tareas")
def tareas():
    filtros = filtros_desde_args(request.args)
    lista = filtrar_tareas(**filtros)
    vista = _vista(request.args.get("vista"))
    columnas = {estado: [t for t in lista if t.estado == estado] for estado in ESTADOS}
    # Enlaces del selector Tabla/Kanban que conservan los filtros actuales.
    args = request.args.to_dict()
    urls_vista = {v: url_for("web.tareas", **{**args, "vista": v}) for v in VISTAS}
    return render_template(
        "lista.html",
        tareas=lista,
        columnas=columnas,
        vista=vista,
        urls_vista=urls_vista,
        filtros=filtros,
        hay_filtros=any(filtros.values()),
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
            return redirect(url_for("web.tareas"))
        flash("No se pudo guardar: revisa los campos marcados.", "error")

    return _render_formulario(None, datos, errores)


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
            flash(f"Cambios guardados en «{tarea.titulo}».", "exito")
            return redirect(url_for("web.tareas"))
        flash("No se pudo guardar: revisa los campos marcados.", "error")
    else:
        datos = tarea.to_dict()

    return _render_formulario(tarea, datos, errores)


def _cambiar_estado(tarea, nuevo):
    anterior = tarea.estado
    tarea.estado = nuevo
    db.session.commit()
    registrar_cambio_estado(anterior, nuevo)
    log.info("Tarea id=%s cambió de estado: %s -> %s (web)", tarea.id, anterior, nuevo)


@bp.post("/tareas/<int:tarea_id>/completar")
def completar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    _cambiar_estado(tarea, "completada")
    flash(f"Tarea «{tarea.titulo}» completada.", "exito")
    return _volver()


@bp.post("/tareas/<int:tarea_id>/reabrir")
def reabrir(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    _cambiar_estado(tarea, "pendiente")
    flash(f"Tarea «{tarea.titulo}» reabierta.", "info")
    return _volver()


@bp.post("/tareas/<int:tarea_id>/estado")
def mover(tarea_id):
    """Cambia el estado desde el Kanban (arrastrar una tarjeta a otra columna)."""
    tarea = db.get_or_404(Task, tarea_id)
    nuevo = (request.form.get("estado") or "").strip().lower()
    if nuevo not in ESTADOS:
        flash("Estado inválido: la tarea no se modificó.", "error")
        return _volver()
    _cambiar_estado(tarea, nuevo)
    flash(f"«{tarea.titulo}» movida a {ETIQUETAS_ESTADO[nuevo]}.", "exito")
    return _volver()


@bp.post("/tareas/<int:tarea_id>/eliminar")
def eliminar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    titulo = tarea.titulo
    db.session.delete(tarea)
    db.session.commit()
    registrar_eliminacion()
    log.info("Tarea eliminada id=%s (web)", tarea_id)
    flash(f"Tarea «{titulo}» eliminada.", "info")
    return _volver()


def _porcentaje(parte, total):
    return round(parte * 100 / total, 1) if total else 0.0


def _gradiente_dona(por_estado, total):
    """CSS conic-gradient para el gráfico de dona: cada estado ocupa su porcentaje."""
    if not total:
        return "var(--superficie-hover) 0 100%"
    tramos, inicio = [], 0.0
    for estado, cantidad in por_estado.items():
        fin = inicio + cantidad * 100 / total
        tramos.append(f"var(--c-{estado}) {inicio:.2f}% {fin:.2f}%")
        inicio = fin
    return ", ".join(tramos)


@bp.get("/estadisticas")
def estadisticas():
    stats = calcular_estadisticas()
    total = stats["total"]
    # Categorías de mayor a menor para el gráfico de barras horizontales.
    categorias = sorted(stats["por_categoria"].items(), key=lambda par: (-par[1], par[0]))
    maximo_prioridad = max(stats["por_prioridad"].values(), default=0)
    return render_template(
        "estadisticas.html",
        stats=stats,
        dona=_gradiente_dona(stats["por_estado"], total),
        porcentajes_estado={e: _porcentaje(c, total) for e, c in stats["por_estado"].items()},
        categorias=[(nombre, c, _porcentaje(c, total)) for nombre, c in categorias],
        maximo_categoria=categorias[0][1] if categorias else 0,
        maximo_prioridad=maximo_prioridad,
    )


@bp.get("/tareas/exportar.<formato>")
def exportar(formato):
    """Descarga la lista filtrada y ordenada (los mismos parámetros que /tareas)."""
    if formato not in FORMATOS:
        abort(404)
    filtros = filtros_desde_args(request.args)
    orden, direccion = orden_desde_args(request.args)
    lista = filtrar_tareas(**filtros, orden=orden, direccion=direccion)
    hoy = date.today()
    if formato == "csv":
        contenido = a_csv(lista, hoy)
    else:
        contenido = a_excel(lista, describir_filtros(filtros, orden, direccion), hoy)
    nombre = f"tareas-{hoy.isoformat()}.{formato}"
    log.info("Exportación %s: %s tareas", formato, len(lista))
    return Response(
        contenido,
        mimetype=FORMATOS[formato],
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
