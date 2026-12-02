"""Pruebas del comando de datos de ejemplo (flask semilla)."""

from datetime import date

from app.consultas import calcular_estadisticas
from app.models import ESTADOS, PRIORIDADES, Cambio, Subtarea, Task
from app.semilla import (
    CHECKLISTS,
    TAREAS_EJEMPLO,
    cargar_semilla,
    comando_semilla,
    tareas_de_ejemplo,
)
from app.validacion import validar_tarea

HOY = date(2026, 12, 3)


def test_datos_de_ejemplo_son_validos_y_variados():
    titulos = [t[0] for t in TAREAS_EJEMPLO]
    assert len(titulos) == len(set(titulos)), "no debe haber títulos repetidos"
    assert {t[5] for t in TAREAS_EJEMPLO} == {"universidad", "trabajo", "personal", "devops"}
    for titulo, descripcion, prioridad, estado, _dias, categoria in TAREAS_EJEMPLO:
        _, errores = validar_tarea(
            {"titulo": titulo, "prioridad": prioridad, "estado": estado, "categoria": categoria}
        )
        assert not errores
        assert len(descripcion) > 20, f"«{titulo}» necesita una descripción útil"
    assert {t[2] for t in TAREAS_EJEMPLO} == set(PRIORIDADES)
    assert {t[3] for t in TAREAS_EJEMPLO} == set(ESTADOS)


def test_fechas_relativas_a_hoy():
    tareas = tareas_de_ejemplo(HOY)
    assert any(t.esta_vencida(HOY) for t in tareas)
    assert any(t.fecha_limite and t.fecha_limite >= HOY for t in tareas)
    assert any(t.fecha_limite is None for t in tareas)


def test_cargar_semilla_guarda_las_tareas(app):
    creadas = cargar_semilla(hoy=HOY)
    assert creadas == len(TAREAS_EJEMPLO)
    assert Task.query.count() == len(TAREAS_EJEMPLO)
    assert calcular_estadisticas(HOY)["vencidas"] > 0


def test_cargar_semilla_con_reiniciar_borra_lo_anterior(app, crear_tarea):
    crear_tarea(titulo="Tarea vieja")
    cargar_semilla(reiniciar=True)
    assert Task.query.filter_by(titulo="Tarea vieja").count() == 0
    assert Task.query.count() == len(TAREAS_EJEMPLO)


def test_sin_reiniciar_conserva_lo_anterior(app, crear_tarea):
    crear_tarea(titulo="Tarea vieja")
    cargar_semilla()
    assert Task.query.count() == len(TAREAS_EJEMPLO) + 1


def test_comando_flask_semilla(app):
    resultado = app.test_cli_runner().invoke(comando_semilla, ["--reiniciar"])
    assert resultado.exit_code == 0
    assert f"{len(TAREAS_EJEMPLO)} tareas de ejemplo cargadas." in resultado.output
    assert Task.query.count() == len(TAREAS_EJEMPLO)


def test_comando_registrado_en_la_app(app):
    assert "semilla" in app.cli.commands


def test_semilla_carga_checklists_e_historial(app):
    cargar_semilla(hoy=HOY)
    titulos = {t[0] for t in TAREAS_EJEMPLO}
    assert set(CHECKLISTS) <= titulos, "cada checklist debe corresponder a una tarea"
    assert Subtarea.query.count() == sum(len(pasos) for pasos in CHECKLISTS.values())
    assert Cambio.query.count() == len(TAREAS_EJEMPLO)
    porcentajes = {t.progreso["porcentaje"] for t in Task.query if t.subtareas}
    assert len(porcentajes) > 1, "la demo debe mostrar distintos niveles de avance"


def test_reiniciar_borra_tambien_subtareas_e_historial(app):
    cargar_semilla(hoy=HOY)
    cargar_semilla(reiniciar=True, hoy=HOY)
    assert Subtarea.query.count() == sum(len(pasos) for pasos in CHECKLISTS.values())
    assert Cambio.query.count() == len(TAREAS_EJEMPLO)
