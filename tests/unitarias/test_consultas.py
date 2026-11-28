"""Pruebas unitarias de filtros, búsqueda y estadísticas."""

from werkzeug.datastructures import MultiDict

from app.consultas import (
    calcular_estadisticas,
    categorias_existentes,
    contar_vencidas,
    filtrar_tareas,
    filtros_desde_args,
)


def _titulos(tareas):
    return {t.titulo for t in tareas}


def test_sin_filtros_devuelve_todas(tareas_variadas):
    assert len(filtrar_tareas()) == 4


def test_filtro_por_estado(tareas_variadas):
    assert _titulos(filtrar_tareas(estado="completada")) == {"Comprar mercado"}


def test_filtro_por_prioridad(tareas_variadas):
    assert _titulos(filtrar_tareas(prioridad="alta")) == {"Informe mensual", "Llamar al banco"}


def test_filtro_por_categoria(tareas_variadas):
    assert _titulos(filtrar_tareas(categoria="estudio")) == {"Estudiar DevOps"}


def test_busqueda_en_titulo_y_descripcion(tareas_variadas):
    assert _titulos(filtrar_tareas(texto="informe")) == {"Informe mensual"}
    assert _titulos(filtrar_tareas(texto="LECHE")) == {"Comprar mercado"}


def test_solo_vencidas_excluye_completadas(tareas_variadas, hoy):
    assert _titulos(filtrar_tareas(solo_vencidas=True, hoy=hoy)) == {"Informe mensual"}


def test_filtros_combinados(tareas_variadas):
    resultado = filtrar_tareas(prioridad="alta", texto="banco")
    assert _titulos(resultado) == {"Llamar al banco"}


def test_orden_por_fecha_limite_y_sin_fecha_al_final(tareas_variadas):
    titulos = [t.titulo for t in filtrar_tareas()]
    assert titulos[0] == "Informe mensual"
    assert titulos[-1] == "Llamar al banco"


def test_contar_vencidas(tareas_variadas, hoy):
    assert contar_vencidas(hoy) == 1


def test_categorias_existentes_ordenadas_y_sin_nulos(tareas_variadas):
    assert categorias_existentes() == ["casa", "estudio", "trabajo"]


def test_estadisticas(tareas_variadas):
    stats = calcular_estadisticas()
    assert stats["total"] == 4
    assert stats["por_estado"] == {"pendiente": 2, "en_progreso": 1, "completada": 1}
    assert stats["por_prioridad"] == {"baja": 1, "media": 1, "alta": 2}
    assert stats["por_categoria"]["sin categoría"] == 1
    assert stats["vencidas"] == 1
    assert stats["porcentaje_completadas"] == 25.0


def test_filtros_desde_args_valores_validos():
    args = MultiDict(
        {
            "estado": "Pendiente",
            "prioridad": "alta",
            "categoria": "Casa",
            "q": " pan ",
            "vencidas": "true",
        }
    )
    assert filtros_desde_args(args) == {
        "estado": "pendiente",
        "prioridad": "alta",
        "categoria": "casa",
        "texto": "pan",
        "solo_vencidas": True,
    }


def test_filtros_desde_args_vacios():
    assert filtros_desde_args(MultiDict()) == {
        "estado": None,
        "prioridad": None,
        "categoria": None,
        "texto": None,
        "solo_vencidas": False,
    }
