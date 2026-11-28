"""Pruebas unitarias de validar_tarea()."""

from datetime import date

import pytest

from app.validacion import MAX_CATEGORIA, MAX_TITULO, validar_tarea


def test_datos_validos_completos():
    limpios, errores = validar_tarea(
        {
            "titulo": "  Estudiar  ",
            "descripcion": " capítulo 3 ",
            "prioridad": "ALTA",
            "estado": "En progreso",
            "fecha_limite": "2026-12-03",
            "categoria": " Universidad ",
        }
    )
    assert errores == {}
    assert limpios == {
        "titulo": "Estudiar",
        "descripcion": "capítulo 3",
        "prioridad": "alta",
        "estado": "en_progreso",
        "fecha_limite": date(2026, 12, 3),
        "categoria": "universidad",
    }


@pytest.mark.parametrize("titulo", ["", "   ", None])
def test_titulo_obligatorio_al_crear(titulo):
    _, errores = validar_tarea({"titulo": titulo})
    assert "titulo" in errores


def test_titulo_faltante_al_crear():
    _, errores = validar_tarea({})
    assert errores == {"titulo": "El título es obligatorio."}


def test_titulo_demasiado_largo():
    _, errores = validar_tarea({"titulo": "a" * (MAX_TITULO + 1)})
    assert "titulo" in errores


@pytest.mark.parametrize("prioridad", ["urgente", "", "1"])
def test_prioridad_invalida(prioridad):
    _, errores = validar_tarea({"titulo": "x", "prioridad": prioridad})
    assert "prioridad" in errores


@pytest.mark.parametrize("estado", ["hecha", "", "cancelada"])
def test_estado_invalido(estado):
    _, errores = validar_tarea({"titulo": "x", "estado": estado})
    assert "estado" in errores


@pytest.mark.parametrize("fecha", ["03/12/2026", "mañana", "2026-13-01"])
def test_fecha_invalida(fecha):
    _, errores = validar_tarea({"titulo": "x", "fecha_limite": fecha})
    assert "fecha_limite" in errores


@pytest.mark.parametrize("fecha", ["", None])
def test_fecha_vacia_se_guarda_como_none(fecha):
    limpios, errores = validar_tarea({"titulo": "x", "fecha_limite": fecha})
    assert errores == {}
    assert limpios["fecha_limite"] is None


def test_categoria_vacia_se_guarda_como_none():
    limpios, _ = validar_tarea({"titulo": "x", "categoria": "   "})
    assert limpios["categoria"] is None


def test_categoria_demasiado_larga():
    _, errores = validar_tarea({"titulo": "x", "categoria": "c" * (MAX_CATEGORIA + 1)})
    assert "categoria" in errores


def test_parcial_permite_omitir_titulo():
    limpios, errores = validar_tarea({"estado": "completada"}, parcial=True)
    assert errores == {}
    assert limpios == {"estado": "completada"}


def test_varios_errores_a_la_vez():
    _, errores = validar_tarea({"titulo": "", "prioridad": "x", "estado": "y"})
    assert set(errores) == {"titulo", "prioridad", "estado"}
