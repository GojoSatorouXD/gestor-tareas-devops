"""Pruebas de la lista de tareas: ordenamiento, paginación, exportar y búsqueda instantánea."""

import re

import pytest


def _html(respuesta):
    return respuesta.get_data(as_text=True)


def _titulos_tabla(html):
    return re.findall(r'<div class="titulo-tarea"><a href="/tareas/\d+">([^<]+)</a>', html)


@pytest.fixture
def muchas_tareas(crear_tarea):
    return [crear_tarea(titulo=f"Tarea {n:02d}") for n in range(1, 24)]


def test_encabezados_ordenables(client, tareas_variadas):
    html = _html(client.get("/tareas"))
    for columna in ("titulo", "categoria", "prioridad", "estado", "fecha"):
        assert f"orden={columna}" in html
    assert "aria-sort" not in html


def test_ordenar_por_columna_y_marcar_encabezado(client, tareas_variadas):
    html = _html(client.get("/tareas?orden=titulo&dir=desc"))
    titulos = _titulos_tabla(html)
    assert titulos == sorted(titulos, reverse=True)
    assert 'aria-sort="descending"' in html
    # Un segundo clic en la misma columna invierte el sentido.
    assert "orden=titulo&amp;dir=asc" in html


def test_paginacion_de_la_tabla(client, muchas_tareas):
    html = _html(client.get("/tareas?orden=titulo"))
    assert len(_titulos_tabla(html)) == 10
    assert "Mostrando <strong>1–10</strong> de <strong>23</strong>" in html
    assert "<strong>23</strong> tareas" in html
    html = _html(client.get("/tareas?orden=titulo&pagina=3"))
    assert _titulos_tabla(html) == ["Tarea 21", "Tarea 22", "Tarea 23"]
    assert 'rel="prev"' in html and 'rel="next"' not in html


def test_paginacion_conserva_filtros_y_orden(client, muchas_tareas):
    html = _html(client.get("/tareas?q=Tarea&orden=titulo"))
    assert "/tareas?q=Tarea&amp;orden=titulo&amp;pagina=2" in html


def test_por_pagina_configurable(client, muchas_tareas):
    html = _html(client.get("/tareas?por_pagina=25"))
    assert len(_titulos_tabla(html)) == 23
    assert 'rel="next"' not in html


@pytest.mark.regresion
def test_pagina_fuera_de_rango_no_falla(client, muchas_tareas):
    for valor in ("999", "-1", "abc"):
        assert client.get(f"/tareas?pagina={valor}").status_code == 200


def test_kanban_no_se_pagina(client, muchas_tareas):
    html = _html(client.get("/tareas?vista=kanban"))
    assert html.count('class="tarjeta tarjeta-kanban') == 23


def test_enlaces_de_exportar_conservan_filtros(client, tareas_variadas):
    html = _html(client.get("/tareas?estado=pendiente&orden=titulo&vista=tabla&pagina=1"))
    assert 'href="/tareas/exportar.csv?estado=pendiente&amp;orden=titulo"' in html
    assert 'href="/tareas/exportar.xlsx?estado=pendiente&amp;orden=titulo"' in html


def test_bloque_de_resultados_para_busqueda_instantanea(client, tareas_variadas):
    html = _html(client.get("/tareas?q=informe"))
    assert 'id="resultados" data-hay-filtros="si"' in html
    assert 'data-hay-filtros="no"' in _html(client.get("/tareas"))


def test_limpiar_oculto_sin_filtros(client):
    assert re.search(r'id="limpiar-filtros"[^>]*hidden', _html(client.get("/tareas")))


def test_script_de_busqueda_instantanea(client):
    js = client.get("/static/js/app.js").get_data(as_text=True)
    assert 'getElementById("resultados")' in js
    assert "history.replaceState" in js
