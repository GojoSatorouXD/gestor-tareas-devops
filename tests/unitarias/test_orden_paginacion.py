"""Pruebas del ordenamiento por columnas y de la paginación."""

from werkzeug.datastructures import MultiDict

from app.consultas import filtrar_tareas, orden_desde_args, paginar


def _titulos(tareas):
    return [t.titulo for t in tareas]


def test_orden_desde_args_valida_los_valores():
    assert orden_desde_args(MultiDict({"orden": "titulo", "dir": "desc"})) == ("titulo", "desc")
    assert orden_desde_args(MultiDict({"orden": "PRIORIDAD"})) == ("prioridad", "asc")
    assert orden_desde_args(MultiDict({"orden": "id;drop", "dir": "x"})) == (None, "asc")
    assert orden_desde_args(MultiDict()) == (None, "asc")


def test_ordenar_por_titulo_sin_distinguir_mayusculas(tareas_variadas):
    asc = _titulos(filtrar_tareas(orden="titulo"))
    assert asc == sorted(asc, key=str.lower)
    assert _titulos(filtrar_tareas(orden="titulo", direccion="desc")) == asc[::-1]


def test_ordenar_por_prioridad_usa_el_peso_y_no_el_alfabeto(tareas_variadas):
    prioridades = [t.prioridad for t in filtrar_tareas(orden="prioridad", direccion="desc")]
    assert prioridades == ["alta", "alta", "media", "baja"]


def test_ordenar_por_estado(tareas_variadas):
    estados = [t.estado for t in filtrar_tareas(orden="estado")]
    assert estados == ["pendiente", "pendiente", "en_progreso", "completada"]


def test_valores_vacios_van_al_final_en_ambas_direcciones(tareas_variadas):
    for direccion in ("asc", "desc"):
        tareas = filtrar_tareas(orden="fecha", direccion=direccion)
        assert tareas[-1].fecha_limite is None
        tareas = filtrar_tareas(orden="categoria", direccion=direccion)
        assert tareas[-1].categoria is None


def test_ordenar_respeta_los_filtros(tareas_variadas):
    assert _titulos(filtrar_tareas(prioridad="alta", orden="titulo")) == [
        "Informe mensual",
        "Llamar al banco",
    ]


def test_paginar_divide_en_paginas():
    pagina = paginar(list(range(23)), pagina=3, por_pagina=10)
    assert pagina["elementos"] == [20, 21, 22]
    assert (pagina["pagina"], pagina["paginas"], pagina["total"]) == (3, 3, 23)
    assert (pagina["desde"], pagina["hasta"]) == (21, 23)
    assert (pagina["anterior"], pagina["siguiente"]) == (2, None)


def test_paginar_ajusta_valores_invalidos():
    datos = list(range(15))
    assert paginar(datos, pagina="abc")["pagina"] == 1
    assert paginar(datos, pagina=-4)["pagina"] == 1
    assert paginar(datos, pagina=99)["pagina"] == 2
    assert paginar(datos, por_pagina=7)["por_pagina"] == 10
    assert paginar(datos, por_pagina="25")["por_pagina"] == 25


def test_paginar_lista_vacia():
    pagina = paginar([])
    assert pagina["elementos"] == []
    assert (pagina["pagina"], pagina["paginas"], pagina["desde"], pagina["hasta"]) == (1, 1, 0, 0)
    assert pagina["anterior"] is None and pagina["siguiente"] is None
