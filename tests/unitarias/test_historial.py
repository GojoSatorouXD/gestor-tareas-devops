"""Pruebas unitarias de subtareas (checklist) e historial de cambios."""

from datetime import date

from app.extensions import db
from app.historial import (
    MAX_DETALLE,
    describir_cambios,
    instantanea,
    registrar,
    registrar_edicion,
)
from app.models import Cambio, Subtarea, Task


def test_progreso_sin_subtareas_es_cero(crear_tarea):
    assert crear_tarea().progreso == {"total": 0, "hechas": 0, "porcentaje": 0}


def test_progreso_cuenta_subtareas_hechas(crear_tarea):
    tarea = crear_tarea()
    for texto, hecha in (("a", True), ("b", False), ("c", True)):
        tarea.subtareas.append(Subtarea(texto=texto, hecha=hecha))
    db.session.commit()
    assert tarea.progreso == {"total": 3, "hechas": 2, "porcentaje": 67}


def test_subtarea_to_dict(crear_tarea):
    tarea = crear_tarea()
    subtarea = Subtarea(texto="Paso 1", tarea=tarea)
    db.session.add(subtarea)
    db.session.commit()
    assert subtarea.to_dict() == {
        "id": subtarea.id,
        "tarea_id": tarea.id,
        "texto": "Paso 1",
        "hecha": False,
    }
    assert "Paso 1" in repr(subtarea)


def test_eliminar_tarea_borra_subtareas_e_historial(crear_tarea):
    tarea = crear_tarea()
    tarea.subtareas.append(Subtarea(texto="x"))
    registrar(tarea, "creada")
    db.session.commit()
    db.session.delete(tarea)
    db.session.commit()
    assert Subtarea.query.count() == 0
    assert Cambio.query.count() == 0


def test_describir_cambios_lista_los_campos_modificados():
    antes = {"titulo": "A", "prioridad": "media", "estado": "pendiente", "descripcion": "x"}
    despues = {
        "titulo": "A",
        "prioridad": "alta",
        "estado": "en_progreso",
        "descripcion": "y",
        "fecha_limite": date(2026, 12, 3),
    }
    texto = describir_cambios(antes, despues)
    assert "prioridad: media → alta" in texto
    assert "estado: Pendiente → En progreso" in texto
    assert "descripción modificada" in texto
    assert "fecha límite: — → 3 dic 2026" in texto
    assert "título" not in texto


def test_describir_cambios_sin_diferencias_es_vacio():
    datos = {"titulo": "A", "prioridad": "baja"}
    assert describir_cambios(datos, dict(datos)) == ""


def test_registrar_recorta_detalles_largos(crear_tarea):
    cambio = registrar(crear_tarea(), "editada", "x" * 400)
    db.session.commit()
    assert len(cambio.detalle) == MAX_DETALLE
    assert cambio.detalle.endswith("…")
    assert cambio.to_dict()["accion"] == "editada"
    assert "editada" in repr(cambio)


def test_registrar_edicion_solo_si_hubo_cambios(crear_tarea):
    tarea = crear_tarea(prioridad="media")
    antes = instantanea(tarea)
    assert registrar_edicion(tarea, antes) is False

    tarea.prioridad = "alta"
    assert registrar_edicion(tarea, antes) is True
    db.session.commit()
    assert tarea.cambios[0].accion == "editada"


def test_cambio_solo_de_estado_se_registra_como_estado(crear_tarea):
    tarea = crear_tarea()
    antes = instantanea(tarea)
    tarea.estado = "completada"
    registrar_edicion(tarea, antes)
    db.session.commit()
    assert tarea.cambios[0].accion == "estado"
    assert tarea.cambios[0].detalle == "estado: Pendiente → Completada"


def test_historial_ordenado_del_mas_reciente_al_mas_antiguo(crear_tarea):
    tarea = crear_tarea()
    registrar(tarea, "creada")
    db.session.commit()
    registrar(tarea, "editada", "segundo")
    db.session.commit()
    db.session.expire(tarea)
    assert [c.accion for c in db.session.get(Task, tarea.id).cambios] == ["editada", "creada"]
