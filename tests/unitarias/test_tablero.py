"""Pruebas unitarias de las consultas del tablero y del formato de fechas."""

from datetime import date, timedelta

import pytest

from app.consultas import actividad_reciente, proximas_a_vencer, tareas_vencidas
from app.formato import fecha_corta, fecha_relativa, urgencia
from app.models import Task

HOY = date(2026, 12, 3)


def test_proximas_a_vencer_ordenadas_y_sin_completadas(crear_tarea, hoy):
    crear_tarea(titulo="Lejana", fecha_limite=hoy + timedelta(days=9))
    crear_tarea(titulo="Hoy", fecha_limite=hoy)
    crear_tarea(titulo="Hecha", fecha_limite=hoy + timedelta(days=1), estado="completada")
    crear_tarea(titulo="Vencida", fecha_limite=hoy - timedelta(days=1))
    crear_tarea(titulo="Sin fecha")
    assert [t.titulo for t in proximas_a_vencer(hoy=hoy)] == ["Hoy", "Lejana"]


def test_proximas_a_vencer_respeta_el_limite(crear_tarea, hoy):
    for dias in range(8):
        crear_tarea(fecha_limite=hoy + timedelta(days=dias))
    assert len(proximas_a_vencer(limite=3, hoy=hoy)) == 3


def test_tareas_vencidas_primero_la_mas_atrasada(crear_tarea, hoy):
    crear_tarea(titulo="Ayer", fecha_limite=hoy - timedelta(days=1))
    crear_tarea(titulo="Semana", fecha_limite=hoy - timedelta(days=7))
    crear_tarea(titulo="Hecha", fecha_limite=hoy - timedelta(days=9), estado="completada")
    assert [t.titulo for t in tareas_vencidas(hoy=hoy)] == ["Semana", "Ayer"]


def test_actividad_reciente_muestra_la_ultima_modificada(crear_tarea):
    primera = crear_tarea(titulo="Primera")
    crear_tarea(titulo="Segunda")
    primera.titulo = "Primera editada"
    from app.extensions import db

    db.session.commit()
    assert actividad_reciente(limite=1)[0].titulo == "Primera editada"


def test_fecha_corta_en_espanol():
    assert fecha_corta(date(2026, 12, 3)) == "3 dic 2026"
    assert fecha_corta(date(2027, 1, 15)) == "15 ene 2027"
    assert fecha_corta(None) == ""


@pytest.mark.parametrize(
    ("dias", "texto"),
    [(0, "Hoy"), (1, "Mañana"), (-1, "Ayer"), (5, "En 5 días"), (-3, "Hace 3 días")],
)
def test_fecha_relativa(dias, texto):
    assert fecha_relativa(HOY + timedelta(days=dias), HOY) == texto


def test_fecha_relativa_sin_fecha():
    assert fecha_relativa(None, HOY) == ""


@pytest.mark.parametrize(
    ("dias", "estado", "clase"),
    [
        (-1, "pendiente", "atrasada"),
        (0, "en_progreso", "urgente"),
        (2, "pendiente", "urgente"),
        (3, "pendiente", ""),
        (-5, "completada", ""),
        (None, "pendiente", ""),
    ],
)
def test_urgencia(dias, estado, clase):
    fecha = HOY + timedelta(days=dias) if dias is not None else None
    assert urgencia(Task(titulo="x", estado=estado, fecha_limite=fecha), HOY) == clase
