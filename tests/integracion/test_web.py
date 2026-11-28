"""Pruebas de integración de las vistas web (HTML)."""

from app.extensions import db
from app.models import Task


def test_inicio_muestra_tareas(client, tareas_variadas):
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert "Mis tareas" in html
    assert "Informe mensual" in html
    assert "4 tarea(s) encontradas" in html


def test_inicio_vacio_invita_a_crear(client):
    html = client.get("/").get_data(as_text=True)
    assert "Crea la primera" in html


def test_inicio_con_filtros(client, tareas_variadas):
    html = client.get("/?prioridad=alta&q=informe").get_data(as_text=True)
    assert "Informe mensual" in html
    assert "Llamar al banco" not in html


def test_inicio_resalta_vencidas(client, tareas_variadas):
    html = client.get("/?vencidas=1").get_data(as_text=True)
    assert "etiqueta-vencida" in html
    assert "1 tarea(s) encontradas" in html


def test_formulario_nueva_se_muestra(client):
    respuesta = client.get("/tareas/nueva")
    assert respuesta.status_code == 200
    assert "Crear tarea" in respuesta.get_data(as_text=True)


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
    tarea = Task.query.one()
    assert tarea.titulo == "Desde la web"
    assert tarea.categoria == "estudio"


def test_crear_desde_formulario_invalido_muestra_errores(client):
    respuesta = client.post("/tareas/nueva", data={"titulo": "", "prioridad": "alta"})
    assert respuesta.status_code == 400
    assert "El título es obligatorio." in respuesta.get_data(as_text=True)
    assert Task.query.count() == 0


def test_editar_muestra_datos_actuales(client, crear_tarea):
    tarea = crear_tarea(titulo="Editar esto")
    html = client.get(f"/tareas/{tarea.id}/editar").get_data(as_text=True)
    assert 'value="Editar esto"' in html
    assert "Guardar cambios" in html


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


def test_completar_tarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar")
    assert respuesta.status_code == 302
    db.session.refresh(tarea)
    assert tarea.estado == "completada"


def test_eliminar_tarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/eliminar")
    assert respuesta.status_code == 302
    assert Task.query.count() == 0


def test_estadisticas_muestra_indicadores(client, tareas_variadas):
    html = client.get("/estadisticas").get_data(as_text=True)
    assert "Estadísticas" in html
    assert "25.0%" in html


def test_pagina_inexistente_muestra_html_404(client):
    respuesta = client.get("/no-existe")
    assert respuesta.status_code == 404
    assert "Error 404" in respuesta.get_data(as_text=True)


def test_error_500_en_web_muestra_html(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/explota")
    def explota():
        raise RuntimeError("fallo simulado")

    respuesta = client.get("/explota")
    assert respuesta.status_code == 500
    assert "Error 500" in respuesta.get_data(as_text=True)
