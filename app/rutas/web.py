"""Vistas web (HTML con Jinja) para gestionar tareas desde el navegador.

| Ruta                          | Vista                                         |
|-------------------------------|-----------------------------------------------|
| GET  /                        | Tablero: resumen, próximas a vencer, vencidas |
| GET  /tareas                  | Lista en tabla o Kanban (?vista=kanban), con  |
|                               | ?orden=&dir= y ?pagina=&por_pagina=           |
| GET/POST /tareas/nueva        | Formulario de creación                        |
| GET/POST /tareas/<id>/editar  | Formulario de edición                         |
| POST /tareas/<id>/completar   | Marca como completada                         |
| POST /tareas/<id>/reabrir     | Vuelve a pendiente una tarea completada       |
| POST /tareas/<id>/estado      | Cambia el estado (arrastrar en el Kanban)     |
| POST /tareas/<id>/eliminar    | Elimina (con modal de confirmación)           |
| GET  /estadisticas            | Gráficos por estado, prioridad y categoría    |
| GET  /acerca                  | Acerca del proyecto: flujo DevOps (diagrama)  |
| GET  /tareas/exportar.<fmt>   | Descarga CSV o Excel con los filtros actuales |
| GET  /tareas/<id>             | Detalle: checklist con progreso e historial   |
| POST /tareas/<id>/subtareas   | Agrega un paso al checklist                   |
| POST .../subtareas/<s>/alternar | Marca o desmarca un paso                    |
| POST .../subtareas/<s>/eliminar | Elimina un paso                             |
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

from .. import acerca as contenido_acerca
from ..consultas import (
    TAMANOS_PAGINA,
    actividad_reciente,
    calcular_estadisticas,
    categorias_existentes,
    filtrar_tareas,
    filtros_desde_args,
    orden_desde_args,
    paginar,
    proximas_a_vencer,
    tareas_vencidas,
)
from ..exportar import FORMATOS, a_csv, a_excel, describir_filtros
from ..extensions import db
from ..historial import instantanea, registrar, registrar_edicion
from ..metricas import registrar_cambio_estado, registrar_creacion, registrar_eliminacion
from ..models import ESTADOS, ETIQUETAS_ESTADO, PRIORIDADES, Subtarea, Task
from ..validacion import MAX_CATEGORIA, MAX_SUBTAREA, MAX_TITULO, validar_subtarea, validar_tarea

bp = Blueprint("web", __name__)
log = logging.getLogger("gestor")

CAMPOS = ("titulo", "descripcion", "prioridad", "estado", "fecha_limite", "categoria")
VISTAS = ("tabla", "kanban")
# Categorías sugeridas en el formulario (además de las que ya existen en la BD).
CATEGORIAS_SUGERIDAS = ("universidad", "trabajo", "personal", "devops")
# Títulos de cada tipo de entrada del historial.
NOMBRES_ACCION = {
    "creada": "Creada",
    "editada": "Editada",
    "estado": "Cambio de estado",
    "subtarea": "Checklist",
}


@bp.app_context_processor
def datos_comunes():
    """Variables disponibles en todas las plantillas."""
    return {
        "estados": ESTADOS,
        "prioridades": PRIORIDADES,
        "etiquetas_estado": ETIQUETAS_ESTADO,
        "grafana_url": current_app.config.get("GRAFANA_URL"),
        "prometheus_url": current_app.config.get("PROMETHEUS_URL"),
        "repo_url": current_app.config.get("REPO_URL"),
    }


def _datos_formulario():
    return {campo: request.form.get(campo, "") for campo in CAMPOS}


def _vista(valor):
    """Solo acepta vistas conocidas; cualquier otro valor usa la tabla."""
    return valor if valor in VISTAS else "tabla"


def _volver(tarea_id=None):
    """Destino después de una acción.

    Se arma con url_for a partir de valores de una lista blanca (no se usa
    request.referrer ni una URL enviada por el usuario): así no hay
    redirecciones abiertas, un hallazgo típico de CodeQL.
    """
    origen = request.form.get("origen")
    if origen == "tablero":
        return redirect(url_for("web.tablero"))
    if origen == "detalle" and tarea_id is not None:
        return redirect(url_for("web.detalle", tarea_id=tarea_id))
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
    orden, direccion = orden_desde_args(request.args)
    lista = filtrar_tareas(**filtros, orden=orden, direccion=direccion)
    vista = _vista(request.args.get("vista"))
    columnas = {estado: [t for t in lista if t.estado == estado] for estado in ESTADOS}
    # La tabla se pagina; el Kanban muestra todas las tareas filtradas.
    pagina = paginar(lista, request.args.get("pagina", 1), request.args.get("por_pagina", 10))
    # Enlaces del selector Tabla/Kanban que conservan los filtros actuales.
    args = request.args.to_dict()
    urls_vista = {v: url_for("web.tareas", **{**args, "vista": v}) for v in VISTAS}

    def url_lista(**cambios):
        """URL de la lista conservando los parámetros actuales (None quita uno)."""
        nuevos = {**args, **cambios}
        return url_for("web.tareas", **{k: v for k, v in nuevos.items() if v is not None})

    def url_orden(columna):
        """Clic en un encabezado: ordena por esa columna; otro clic invierte el sentido."""
        siguiente = "desc" if orden == columna and direccion == "asc" else "asc"
        return url_lista(orden=columna, dir=siguiente, pagina=None)

    # La descarga usa los mismos filtros y orden (sin vista ni paginación).
    args_exportar = {k: v for k, v in args.items() if k not in ("vista", "pagina", "por_pagina")}
    urls_exportar = {f: url_for("web.exportar", formato=f, **args_exportar) for f in FORMATOS}
    return render_template(
        "lista.html",
        tareas=lista,
        pagina=pagina,
        orden=orden,
        direccion=direccion,
        url_lista=url_lista,
        url_orden=url_orden,
        urls_exportar=urls_exportar,
        tamanos_pagina=TAMANOS_PAGINA,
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
            registrar(tarea, "creada", "Tarea creada desde la web")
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
            antes = instantanea(tarea)
            for campo, valor in limpios.items():
                setattr(tarea, campo, valor)
            registrar_edicion(tarea, antes)
            db.session.commit()
            registrar_cambio_estado(antes["estado"], tarea.estado)
            log.info("Tarea actualizada id=%s (web)", tarea.id)
            flash(f"Cambios guardados en «{tarea.titulo}».", "exito")
            return redirect(url_for("web.detalle", tarea_id=tarea.id))
        flash("No se pudo guardar: revisa los campos marcados.", "error")
    else:
        datos = tarea.to_dict()

    return _render_formulario(tarea, datos, errores)


def _cambiar_estado(tarea, nuevo):
    antes = instantanea(tarea)
    anterior = tarea.estado
    tarea.estado = nuevo
    registrar_edicion(tarea, antes)
    db.session.commit()
    registrar_cambio_estado(anterior, nuevo)
    log.info("Tarea id=%s cambió de estado: %s -> %s (web)", tarea.id, anterior, nuevo)


@bp.post("/tareas/<int:tarea_id>/completar")
def completar(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    _cambiar_estado(tarea, "completada")
    flash(f"Tarea «{tarea.titulo}» completada.", "exito")
    return _volver(tarea.id)


@bp.post("/tareas/<int:tarea_id>/reabrir")
def reabrir(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    _cambiar_estado(tarea, "pendiente")
    flash(f"Tarea «{tarea.titulo}» reabierta.", "info")
    return _volver(tarea.id)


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


# --- Detalle de una tarea: checklist (subtareas) e historial -----------------


@bp.get("/tareas/<int:tarea_id>")
def detalle(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    return render_template(
        "detalle.html",
        tarea=tarea,
        hoy=date.today(),
        max_subtarea=MAX_SUBTAREA,
        nombres_accion=NOMBRES_ACCION,
    )


def _subtarea_de(tarea, subtarea_id):
    """La subtarea debe pertenecer a la tarea de la URL (si no, 404)."""
    subtarea = db.session.get(Subtarea, subtarea_id)
    if subtarea is None or subtarea.tarea_id != tarea.id:
        abort(404)
    return subtarea


def _ir_al_checklist(tarea):
    return redirect(url_for("web.detalle", tarea_id=tarea.id, _anchor="checklist"))


@bp.post("/tareas/<int:tarea_id>/subtareas")
def agregar_subtarea(tarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    texto, error = validar_subtarea(request.form.get("texto"))
    if error:
        flash(error, "error")
        return _ir_al_checklist(tarea)
    tarea.subtareas.append(Subtarea(texto=texto))
    registrar(tarea, "subtarea", f"Paso agregado: «{texto}»")
    db.session.commit()
    log.info("Subtarea agregada a la tarea id=%s (web)", tarea.id)
    return _ir_al_checklist(tarea)


@bp.post("/tareas/<int:tarea_id>/subtareas/<int:subtarea_id>/alternar")
def alternar_subtarea(tarea_id, subtarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    subtarea = _subtarea_de(tarea, subtarea_id)
    subtarea.hecha = not subtarea.hecha
    accion = "completado" if subtarea.hecha else "desmarcado"
    registrar(tarea, "subtarea", f"Paso {accion}: «{subtarea.texto}»")
    db.session.commit()
    progreso = tarea.progreso
    if (
        progreso["total"]
        and progreso["hechas"] == progreso["total"]
        and tarea.estado != "completada"
    ):
        flash("¡Checklist completo! Ya puedes marcar la tarea como completada.", "exito")
    return _ir_al_checklist(tarea)


@bp.post("/tareas/<int:tarea_id>/subtareas/<int:subtarea_id>/eliminar")
def eliminar_subtarea(tarea_id, subtarea_id):
    tarea = db.get_or_404(Task, tarea_id)
    subtarea = _subtarea_de(tarea, subtarea_id)
    registrar(tarea, "subtarea", f"Paso eliminado: «{subtarea.texto}»")
    tarea.subtareas.remove(subtarea)
    db.session.commit()
    return _ir_al_checklist(tarea)


@bp.get("/acerca")
def acerca():
    config = current_app.config
    return render_template(
        "acerca.html",
        pasos=contenido_acerca.PASOS,
        recorrido=contenido_acerca.RECORRIDO,
        requisitos=contenido_acerca.REQUISITOS,
        enlaces=contenido_acerca.enlaces(
            config["REPO_URL"], config["GRAFANA_URL"], config["PROMETHEUS_URL"]
        ),
        version=config.get("VERSION"),
    )
