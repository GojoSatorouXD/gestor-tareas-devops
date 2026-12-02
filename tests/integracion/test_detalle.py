"""Pruebas de la vista de detalle: checklist (subtareas) e historial de cambios."""

from datetime import UTC, datetime

import pytest

from app.extensions import db
from app.formato import fecha_hora
from app.models import Cambio, Subtarea, Task
from app.validacion import MAX_SUBTAREA, validar_subtarea


def _html(respuesta):
    return respuesta.get_data(as_text=True)


def _con_pasos(crear_tarea, *pasos):
    tarea = crear_tarea(titulo="Preparar sustentación")
    for texto, hecha in pasos:
        tarea.subtareas.append(Subtarea(texto=texto, hecha=hecha))
    db.session.commit()
    return tarea


def test_detalle_muestra_datos_checklist_e_historial(client, crear_tarea):
    tarea = _con_pasos(crear_tarea, ("Diapositivas", True), ("Ensayo", False))
    html = _html(client.get(f"/tareas/{tarea.id}"))
    assert "Preparar sustentación" in html
    assert "Diapositivas" in html and "Ensayo" in html
    assert "1 de 2 pasos" in html
    assert 'aria-valuenow="50"' in html
    assert "Historial de cambios" in html
    assert f"/api/tasks/{tarea.id}" in html


def test_detalle_sin_subtareas_ni_historial(client, crear_tarea):
    html = _html(client.get(f"/tareas/{crear_tarea().id}"))
    assert "Divide la tarea en pasos pequeños" in html
    assert "todavía no tiene cambios" in html


def test_detalle_inexistente_404(client):
    assert client.get("/tareas/999").status_code == 404


def test_lista_enlaza_al_detalle_y_muestra_progreso(client, crear_tarea):
    tarea = _con_pasos(crear_tarea, ("a", True), ("b", False), ("c", False))
    html = _html(client.get("/tareas"))
    assert f'href="/tareas/{tarea.id}"' in html
    assert "1/3" in html
    assert "1/3" in _html(client.get("/tareas?vista=kanban"))


def test_agregar_subtarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/subtareas", data={"texto": "  Paso uno  "})
    assert respuesta.status_code == 302
    assert respuesta.location == f"/tareas/{tarea.id}#checklist"
    assert [s.texto for s in tarea.subtareas] == ["Paso uno"]
    assert tarea.cambios[0].detalle == "Paso agregado: «Paso uno»"


@pytest.mark.parametrize("texto", ["", "   ", "x" * (MAX_SUBTAREA + 1)])
def test_agregar_subtarea_invalida_no_guarda(client, crear_tarea, texto):
    tarea = crear_tarea()
    client.post(f"/tareas/{tarea.id}/subtareas", data={"texto": texto})
    assert Subtarea.query.count() == 0
    html = _html(client.get(f"/tareas/{tarea.id}"))
    assert "no puede" in html


def test_alternar_subtarea(client, crear_tarea):
    tarea = _con_pasos(crear_tarea, ("Único paso", False))
    subtarea = tarea.subtareas[0]
    client.post(f"/tareas/{tarea.id}/subtareas/{subtarea.id}/alternar")
    assert subtarea.hecha is True
    # Al completar todo el checklist se sugiere completar la tarea.
    assert "Checklist completo" in _html(client.get(f"/tareas/{tarea.id}"))
    client.post(f"/tareas/{tarea.id}/subtareas/{subtarea.id}/alternar")
    assert subtarea.hecha is False
    assert [c.detalle for c in tarea.cambios][:2] == [
        "Paso desmarcado: «Único paso»",
        "Paso completado: «Único paso»",
    ]


def test_eliminar_subtarea(client, crear_tarea):
    tarea = _con_pasos(crear_tarea, ("Borrar", False))
    client.post(f"/tareas/{tarea.id}/subtareas/{tarea.subtareas[0].id}/eliminar")
    assert Subtarea.query.count() == 0
    assert tarea.cambios[0].detalle == "Paso eliminado: «Borrar»"


@pytest.mark.regresion
def test_no_se_puede_tocar_la_subtarea_de_otra_tarea(client, crear_tarea):
    """Seguridad: el id de la subtarea debe pertenecer a la tarea de la URL."""
    ajena = _con_pasos(crear_tarea, ("Ajena", False))
    otra = crear_tarea(titulo="Otra")
    sid = ajena.subtareas[0].id
    for accion in ("alternar", "eliminar"):
        assert client.post(f"/tareas/{otra.id}/subtareas/{sid}/{accion}").status_code == 404
    assert Subtarea.query.count() == 1
    assert client.post("/tareas/999/subtareas", data={"texto": "x"}).status_code == 404


def test_crear_desde_la_web_registra_historial(client):
    client.post(
        "/tareas/nueva", data={"titulo": "Nueva", "prioridad": "media", "estado": "pendiente"}
    )
    tarea = Task.query.one()
    assert [c.accion for c in tarea.cambios] == ["creada"]


def test_editar_registra_los_campos_que_cambiaron_y_va_al_detalle(client, crear_tarea):
    tarea = crear_tarea(titulo="Original", prioridad="baja")
    respuesta = client.post(
        f"/tareas/{tarea.id}/editar",
        data={"titulo": "Original", "prioridad": "alta", "estado": "pendiente"},
    )
    assert respuesta.location == f"/tareas/{tarea.id}"
    assert tarea.cambios[0].accion == "editada"
    assert "prioridad: baja → alta" in tarea.cambios[0].detalle


def test_completar_y_reabrir_registran_cambio_de_estado(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar", data={"origen": "detalle"})
    assert respuesta.location == f"/tareas/{tarea.id}"
    client.post(f"/tareas/{tarea.id}/reabrir")
    assert [c.detalle for c in tarea.cambios] == [
        "estado: Completada → Pendiente",
        "estado: Pendiente → Completada",
    ]


def test_eliminar_desde_el_detalle_vuelve_a_la_lista(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/eliminar", data={"origen": "detalle"})
    assert respuesta.location == "/tareas"
    assert Cambio.query.count() == 0


def test_validar_subtarea():
    assert validar_subtarea("  ok ") == ("ok", None)
    assert validar_subtarea(None)[1]


def test_fecha_hora_convierte_utc_a_hora_local():
    assert fecha_hora(None) == ""
    momento = datetime(2026, 12, 3, 15, 30, tzinfo=UTC)
    local = momento.astimezone()
    assert fecha_hora(momento) == f"{local.day} dic 2026 · {local:%H:%M}"
    # Sin zona (como lo devuelve SQLite) se asume UTC.
    assert fecha_hora(momento.replace(tzinfo=None)) == fecha_hora(momento)
