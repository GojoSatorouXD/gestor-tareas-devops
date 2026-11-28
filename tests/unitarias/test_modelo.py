"""Pruebas unitarias del modelo Task."""

from datetime import timedelta

from app.models import Task


def test_valores_por_defecto(crear_tarea):
    tarea = crear_tarea(titulo="Solo título")
    assert tarea.prioridad == "media"
    assert tarea.estado == "pendiente"
    assert tarea.descripcion == ""
    assert tarea.fecha_limite is None
    assert tarea.creada_en is not None


def test_no_vencida_sin_fecha_limite(hoy):
    assert Task(titulo="x", estado="pendiente").esta_vencida(hoy) is False


def test_vencida_si_fecha_pasada_y_no_completada(hoy):
    tarea = Task(titulo="x", estado="pendiente", fecha_limite=hoy - timedelta(days=1))
    assert tarea.esta_vencida(hoy) is True


def test_en_progreso_con_fecha_pasada_esta_vencida(hoy):
    tarea = Task(titulo="x", estado="en_progreso", fecha_limite=hoy - timedelta(days=10))
    assert tarea.esta_vencida(hoy) is True


def test_no_vencida_si_fecha_futura(hoy):
    tarea = Task(titulo="x", estado="pendiente", fecha_limite=hoy + timedelta(days=1))
    assert tarea.esta_vencida(hoy) is False


def test_to_dict_contiene_todos_los_campos(crear_tarea, hoy):
    tarea = crear_tarea(titulo="Dict", categoria="trabajo", fecha_limite=hoy)
    datos = tarea.to_dict()
    assert datos["titulo"] == "Dict"
    assert datos["categoria"] == "trabajo"
    assert datos["fecha_limite"] == hoy.isoformat()
    assert datos["vencida"] is False
    assert set(datos) == {
        "id",
        "titulo",
        "descripcion",
        "prioridad",
        "estado",
        "fecha_limite",
        "categoria",
        "vencida",
        "creada_en",
        "actualizada_en",
    }


def test_repr_muestra_id_y_titulo(crear_tarea):
    tarea = crear_tarea(titulo="Repr")
    assert repr(tarea) == f"<Task {tarea.id} 'Repr'>"
