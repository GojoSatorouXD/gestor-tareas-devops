"""Pruebas de integración de las vistas web (HTML)."""

import re
from datetime import timedelta

import pytest

from app.extensions import db
from app.models import Task


def _html(respuesta):
    return respuesta.get_data(as_text=True)


# --- Layout común ---------------------------------------------------------


def test_layout_tiene_barra_lateral_con_enlaces(client):
    html = _html(client.get("/"))
    for texto in ("Tablero", "Tareas", "Nueva tarea", "Estadísticas", "Grafana", "Prometheus"):
        assert texto in html
    assert 'href="/health"' in html
    assert 'href="http://localhost:3000"' in html
    assert 'href="http://localhost:9090"' in html
    assert "Gestor de Tareas" in html


def test_enlaces_de_observabilidad_configurables(app, client):
    app.config["GRAFANA_URL"] = "http://grafana.ejemplo:3000"
    assert 'href="http://grafana.ejemplo:3000"' in _html(client.get("/"))


def test_menu_marca_la_pagina_actual(client):
    html = _html(client.get("/estadisticas"))
    assert re.search(r'href="/estadisticas"\s+aria-current=page', html)


def test_estaticos_propios_sin_cdn(client):
    html = _html(client.get("/"))
    assert "/static/css/estilos.css" in html
    assert "/static/js/app.js" in html
    # Funciona sin internet: no se carga nada de dominios externos.
    assert not re.search(r'<(script|link)[^>]+(src|href)="https?://', html)
    for ruta in ("/static/css/estilos.css", "/static/js/app.js", "/static/js/tema.js"):
        assert client.get(ruta).status_code == 200


def test_modal_de_eliminar_en_todas_las_paginas(client):
    html = _html(client.get("/tareas"))
    assert 'id="modal-eliminar"' in html
    assert "Esta acción no se puede deshacer" in html


# --- Tablero ----------------------------------------------------------------


def test_tablero_muestra_resumen(client, tareas_variadas):
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    html = _html(respuesta)
    assert "<h1>Tablero</h1>" in html
    assert "Próximas a vencer" in html
    assert "25.0%" in html  # 1 de 4 completadas
    assert 'aria-valuenow="25.0"' in html


def test_tablero_lista_proximas_y_vencidas(client, tareas_variadas):
    html = _html(client.get("/"))
    # "Estudiar DevOps" vence en 5 días; "Informe mensual" está vencida hace 3.
    assert "Estudiar DevOps" in html
    assert "En 5 días" in html
    assert "Informe mensual" in html
    assert "Hace 3 días" in html
    assert "badge-vencida" in html


def test_tablero_vacio_invita_a_crear(client):
    html = _html(client.get("/"))
    assert "No hay tareas, crea la primera" in html
    assert "Crea la primera tarea" in html


def test_acciones_del_tablero_vuelven_al_tablero(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar", data={"origen": "tablero"})
    assert respuesta.location == "/"


# --- Lista de tareas: tabla -------------------------------------------------


def test_lista_muestra_tareas_y_contador(client, tareas_variadas):
    html = _html(client.get("/tareas"))
    assert "Informe mensual" in html
    assert "<strong>4</strong> tareas" in html
    assert '<table class="tabla">' in html


def test_lista_con_filtros(client, tareas_variadas):
    html = _html(client.get("/tareas?prioridad=alta&q=informe"))
    assert "Informe mensual" in html
    assert "Llamar al banco" not in html
    assert "<strong>1</strong> tarea" in html
    assert "con los filtros aplicados" in html
    assert "Limpiar" in html


def test_lista_resalta_vencidas(client, tareas_variadas):
    html = _html(client.get("/tareas?vencidas=1"))
    assert "fila-vencida" in html
    assert "badge-vencida" in html
    assert "<strong>1</strong> tarea" in html


def test_lista_vacia_ilustrada(client):
    html = _html(client.get("/tareas"))
    assert "No hay tareas, crea la primera" in html
    assert 'class="ilustracion"' in html


def test_lista_sin_resultados_ofrece_quitar_filtros(client, tareas_variadas):
    html = _html(client.get("/tareas?q=no-existe-nada"))
    assert "Ninguna tarea coincide con los filtros" in html
    assert "Quitar filtros" in html


def _acciones_de_cada_fila(html):
    filas = re.findall(r'<div class="acciones-tarea">(.*?)</div>', html, flags=re.S)
    return [re.findall(r'data-tip="([^"]+)"', fila) for fila in filas]


def test_cada_fila_tiene_siempre_tres_acciones_en_el_mismo_orden(client, tareas_variadas):
    acciones = _acciones_de_cada_fila(_html(client.get("/tareas")))
    assert len(acciones) == 4
    for fila in acciones:
        assert len(fila) == 3
        assert fila[0] in ("Completar", "Reabrir")
        assert fila[1:] == ["Editar", "Eliminar"]
    # La tarea completada ofrece "Reabrir" en lugar de "Completar".
    assert sum(fila[0] == "Reabrir" for fila in acciones) == 1


def test_eliminar_usa_modal_de_confirmacion(client, crear_tarea):
    crear_tarea(titulo="Borrar con cuidado")
    html = _html(client.get("/tareas"))
    assert 'class="js-eliminar" data-titulo="Borrar con cuidado"' in html


# --- Lista de tareas: Kanban ------------------------------------------------


def test_vista_kanban_agrupa_por_estado(client, tareas_variadas):
    html = _html(client.get("/tareas?vista=kanban"))
    assert '<div class="kanban">' in html
    for estado in ("pendiente", "en_progreso", "completada"):
        assert f'data-estado="{estado}" aria-label=' in html
    assert html.count('class="tarjeta tarjeta-kanban') == 4
    assert 'draggable="true"' in html


def test_selector_de_vista_conserva_filtros(client, tareas_variadas):
    html = _html(client.get("/tareas?prioridad=alta"))
    assert 'href="/tareas?prioridad=alta&amp;vista=kanban"' in html


def test_vista_desconocida_usa_la_tabla(client, tareas_variadas):
    html = _html(client.get("/tareas?vista=otra"))
    assert '<table class="tabla">' in html


def test_acciones_en_kanban_vuelven_al_kanban(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar", data={"vista": "kanban"})
    assert respuesta.location == "/tareas?vista=kanban"


# --- Cambios de estado ------------------------------------------------------


def test_completar_tarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar")
    assert respuesta.status_code == 302
    db.session.refresh(tarea)
    assert tarea.estado == "completada"


def test_reabrir_tarea_completada(client, crear_tarea):
    tarea = crear_tarea(estado="completada")
    respuesta = client.post(f"/tareas/{tarea.id}/reabrir")
    assert respuesta.status_code == 302
    db.session.refresh(tarea)
    assert tarea.estado == "pendiente"


@pytest.mark.parametrize("estado", ["pendiente", "en_progreso", "completada"])
def test_mover_tarea_en_kanban(client, crear_tarea, estado):
    tarea = crear_tarea(estado="pendiente" if estado != "pendiente" else "en_progreso")
    respuesta = client.post(
        f"/tareas/{tarea.id}/estado", data={"estado": estado, "vista": "kanban"}
    )
    assert respuesta.location == "/tareas?vista=kanban"
    db.session.refresh(tarea)
    assert tarea.estado == estado


def test_mover_a_estado_invalido_no_cambia_nada(client, crear_tarea):
    tarea = crear_tarea()
    client.post(f"/tareas/{tarea.id}/estado", data={"estado": "archivada"})
    db.session.refresh(tarea)
    assert tarea.estado == "pendiente"
    assert "Estado inválido" in _html(client.get("/tareas"))


def test_eliminar_tarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/eliminar")
    assert respuesta.status_code == 302
    assert Task.query.count() == 0


def test_acciones_sobre_tarea_inexistente_dan_404(client):
    for accion in ("completar", "reabrir", "estado", "eliminar"):
        assert client.post(f"/tareas/999/{accion}").status_code == 404


# --- Mensajes flash (toasts) ------------------------------------------------


def test_toast_de_exito_al_crear(client):
    respuesta = client.post(
        "/tareas/nueva",
        data={"titulo": "Con aviso", "prioridad": "media", "estado": "pendiente"},
        follow_redirects=True,
    )
    html = _html(respuesta)
    assert 'class="toast toast-exito"' in html
    assert "Tarea «Con aviso» creada." in html


def test_toast_informativo_al_eliminar(client, crear_tarea):
    tarea = crear_tarea(titulo="Adiós")
    html = _html(client.post(f"/tareas/{tarea.id}/eliminar", follow_redirects=True))
    assert 'class="toast toast-info"' in html
    assert "Tarea «Adiós» eliminada." in html


# --- Formulario -------------------------------------------------------------


def test_formulario_nueva_se_muestra(client):
    respuesta = client.get("/tareas/nueva")
    assert respuesta.status_code == 200
    html = _html(respuesta)
    assert "Crear tarea" in html
    assert 'id="form-tarea"' in html
    # Mensajes de ayuda y categorías sugeridas.
    assert "Si pasa esta fecha sin completarla" in html
    for categoria in ("universidad", "trabajo", "personal", "devops"):
        assert f'data-valor="{categoria}"' in html


def test_crear_desde_formulario(client):
    respuesta = client.post(
        "/tareas/nueva",
        data={
            "titulo": "Desde la web",
            "descripcion": "",
            "prioridad": "alta",
            "estado": "pendiente",
            "fecha_limite": "2026-12-03",
            "categoria": "Estudio",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta.location == "/tareas"
    tarea = Task.query.one()
    assert tarea.titulo == "Desde la web"
    assert tarea.categoria == "estudio"


def test_crear_desde_formulario_invalido_muestra_errores(client):
    respuesta = client.post("/tareas/nueva", data={"titulo": "", "prioridad": "alta"})
    assert respuesta.status_code == 400
    html = _html(respuesta)
    assert "El título es obligatorio." in html
    assert "No se pudo guardar la tarea" in html
    assert 'aria-invalid="true"' in html
    assert 'class="toast toast-error"' in html
    assert Task.query.count() == 0


def test_formulario_invalido_conserva_lo_escrito(client):
    respuesta = client.post(
        "/tareas/nueva", data={"titulo": "Algo", "fecha_limite": "mañana", "descripcion": "Nota"}
    )
    html = _html(respuesta)
    assert "Fecha inválida" in html
    assert 'value="Algo"' in html
    assert ">Nota</textarea>" in html


def test_editar_muestra_datos_actuales(client, crear_tarea):
    tarea = crear_tarea(titulo="Editar esto", prioridad="alta")
    html = _html(client.get(f"/tareas/{tarea.id}/editar"))
    assert 'value="Editar esto"' in html
    assert "Guardar cambios" in html
    assert re.search(r'value="alta"\s+checked', html)
    assert f"Tarea #{tarea.id}" in html


def test_editar_guarda_cambios(client, crear_tarea):
    tarea = crear_tarea(titulo="Antes")
    respuesta = client.post(
        f"/tareas/{tarea.id}/editar",
        data={
            "titulo": "Después",
            "prioridad": "baja",
            "estado": "en_progreso",
            "fecha_limite": "",
            "categoria": "",
        },
    )
    assert respuesta.status_code == 302
    db.session.refresh(tarea)
    assert tarea.titulo == "Después"
    assert tarea.estado == "en_progreso"


def test_editar_invalido_devuelve_400(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/editar", data={"titulo": ""})
    assert respuesta.status_code == 400


# --- Estadísticas -----------------------------------------------------------


def test_estadisticas_muestra_graficos(client, tareas_variadas):
    html = _html(client.get("/estadisticas"))
    assert "<h1>Estadísticas</h1>" in html
    assert "25.0%" in html
    assert "conic-gradient(var(--c-pendiente) 0.00% 50.00%" in html
    assert "Por prioridad" in html
    assert "Por categoría" in html
    # Categorías ordenadas de mayor a menor; las tareas sin categoría se agrupan.
    assert "sin categoría" in html


def test_estadisticas_sin_tareas(client):
    html = _html(client.get("/estadisticas"))
    assert "Sin datos todavía" in html
    assert "var(--superficie-hover) 0 100%" in html


# --- Páginas de error -------------------------------------------------------


def test_pagina_inexistente_muestra_html_404(client):
    respuesta = client.get("/no-existe")
    assert respuesta.status_code == 404
    assert "Error 404" in _html(respuesta)


def test_error_500_en_web_muestra_html(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/explota")
    def explota():
        raise RuntimeError("fallo simulado")

    respuesta = client.get("/explota")
    assert respuesta.status_code == 500
    assert "Error 500" in _html(respuesta)


def test_tarea_completada_con_fecha_muestra_fecha_y_no_vencida(client, crear_tarea, hoy):
    crear_tarea(titulo="Hecha", estado="completada", fecha_limite=hoy - timedelta(days=10))
    html = _html(client.get("/tareas"))
    assert "fila-completada" in html
    assert "fila-vencida" not in html
