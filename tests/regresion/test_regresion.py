"""Pruebas de regresión.

Una prueba de regresión protege un comportamiento que ya funciona (o un error
que ya se corrigió) para que un cambio futuro no lo rompa sin que nos demos
cuenta. Cada prueba explica qué protege.

Se ejecutan solas con:  pytest -m regresion
"""

from datetime import timedelta

import pytest

from app.consultas import calcular_estadisticas

pytestmark = pytest.mark.regresion


def test_tarea_completada_con_fecha_pasada_no_cuenta_como_vencida(client, crear_tarea, hoy):
    """Regla de negocio: completar una tarea atrasada la saca de 'vencidas'."""
    crear_tarea(estado="completada", fecha_limite=hoy - timedelta(days=30))
    assert calcular_estadisticas(hoy)["vencidas"] == 0
    assert client.get("/api/tasks?vencidas=true").get_json() == []


def test_tarea_que_vence_hoy_no_esta_vencida(crear_tarea, hoy):
    """Caso borde: la fecha límite es el propio día, todavía hay tiempo."""
    tarea = crear_tarea(fecha_limite=hoy)
    assert tarea.esta_vencida(hoy) is False


def test_estadisticas_sin_tareas_no_divide_por_cero(app):
    """Sin tareas el porcentaje debe ser 0 y no lanzar ZeroDivisionError."""
    stats = calcular_estadisticas()
    assert stats["total"] == 0
    assert stats["porcentaje_completadas"] == 0.0


def test_pagina_estadisticas_sin_tareas_carga(client):
    """La plantilla también calcula porcentajes: no debe fallar con total 0."""
    assert client.get("/estadisticas").status_code == 200


def test_patch_sin_titulo_no_borra_el_titulo(client, crear_tarea):
    """Una actualización parcial no debe exigir ni vaciar campos no enviados."""
    tarea = crear_tarea(titulo="Importante")
    datos = client.patch(f"/api/tasks/{tarea.id}", json={"prioridad": "alta"}).get_json()
    assert datos["titulo"] == "Importante"


def test_busqueda_no_distingue_mayusculas(client, crear_tarea):
    crear_tarea(titulo="Revisar Pipeline")
    assert len(client.get("/api/tasks?q=pipeline").get_json()) == 1
    assert len(client.get("/api/tasks?q=PIPELINE").get_json()) == 1


def test_filtros_invalidos_se_ignoran_en_vez_de_fallar(client, tareas_variadas):
    """Un valor desconocido en la URL no debe producir error 500 ni filtrar todo."""
    respuesta = client.get("/api/tasks?estado=inexistente&prioridad=urgente")
    assert respuesta.status_code == 200
    assert len(respuesta.get_json()) == 4


def test_json_conserva_tildes_y_enie(client):
    """Las respuestas JSON muestran 'ñ' y tildes sin escapes \\uXXXX."""
    client.post("/api/tasks", json={"titulo": "Diseño de la sustentación"})
    crudo = client.get("/api/tasks").get_data(as_text=True)
    assert "Diseño" in crudo


def test_contrato_de_la_api_no_cambia(client):
    """Clientes externos dependen de estos campos: quitar uno rompería la integración."""
    datos = client.post("/api/tasks", json={"titulo": "Contrato"}).get_json()
    for campo in ("id", "titulo", "descripcion", "prioridad", "estado", "fecha_limite"):
        assert campo in datos
    assert {"categoria", "vencida", "creada_en", "actualizada_en"} <= set(datos)


def test_completar_redirige_a_ruta_interna(client, crear_tarea):
    """Seguridad: antes se redirigía a request.referrer (open redirect)."""
    tarea = crear_tarea()
    respuesta = client.post(
        f"/tareas/{tarea.id}/completar", headers={"Referer": "https://sitio-malicioso.example"}
    )
    assert respuesta.status_code == 302
    assert respuesta.location == "/tareas"


@pytest.mark.parametrize(
    "datos",
    [
        {"origen": "https://sitio-malicioso.example"},
        {"vista": "https://sitio-malicioso.example"},
        {"vista": "//sitio-malicioso.example", "origen": "tareas"},
    ],
)
def test_parametros_de_retorno_no_permiten_redireccion_abierta(client, crear_tarea, datos):
    """Seguridad: los campos ocultos 'vista' y 'origen' solo aceptan valores de una
    lista blanca; cualquier otro valor vuelve a la lista de tareas."""
    tarea = crear_tarea()
    respuesta = client.post(f"/tareas/{tarea.id}/completar", data=datos)
    assert respuesta.location == "/tareas"


def test_cambios_de_estado_desde_la_web_actualizan_metricas(client, crear_tarea):
    """Rediseño de la UI: completar desde el Kanban (arrastrar) debe seguir sumando a
    gestor_tareas_completadas_total, igual que el botón y la API."""
    from app.metricas import TAREAS_COMPLETADAS

    tarea = crear_tarea()
    antes = TAREAS_COMPLETADAS._value.get()
    client.post(f"/tareas/{tarea.id}/estado", data={"estado": "completada"})
    client.post(f"/tareas/{tarea.id}/estado", data={"estado": "completada"})  # ya lo estaba
    assert TAREAS_COMPLETADAS._value.get() == antes + 1


def test_la_lista_sigue_respondiendo_en_la_ruta_antigua_de_filtros(client, tareas_variadas):
    """Antes la lista estaba en "/": un enlace viejo como /?vencidas=1 no debe dar error."""
    assert client.get("/?vencidas=1").status_code == 200


def test_errores_de_la_api_siempre_en_json(client):
    """Los clientes de la API no deben recibir HTML aunque la ruta no exista."""
    respuesta = client.get("/api/no-existe")
    assert respuesta.status_code == 404
    assert respuesta.is_json


def test_categoria_se_normaliza_para_no_duplicar_filtros(client):
    """'Trabajo' y 'trabajo ' deben ser la misma categoría."""
    client.post("/api/tasks", json={"titulo": "a", "categoria": "Trabajo"})
    client.post("/api/tasks", json={"titulo": "b", "categoria": "trabajo "})
    assert len(client.get("/api/tasks?categoria=trabajo").get_json()) == 2


def test_arranque_fuera_de_modo_pruebas_registra_inicio(caplog):
    """Error real encontrado al levantar Docker: el log de inicio usaba db.engine
    fuera del contexto de la aplicación y Gunicorn no podía arrancar."""
    from app import create_app
    from app.config import TestingConfig
    from app.extensions import db

    class ConfigProduccionSimulada(TestingConfig):
        TESTING = False

    with caplog.at_level("INFO", logger="gestor"):
        aplicacion = create_app(ConfigProduccionSimulada)
    assert "Aplicación iniciada (base de datos: sqlite)" in caplog.text
    with aplicacion.app_context():
        db.engine.dispose()


def test_log_injection_no_permite_falsificar_lineas(client, caplog):
    """Seguridad (CodeQL py/log-injection): un salto de línea en la URL (%0A) no debe
    crear una línea nueva en el log que parezca un evento real."""
    import logging

    with caplog.at_level(logging.INFO, logger="gestor.peticiones"):
        client.get("/api/tasks/1%0A2026-01-01 | INFO | gestor | Login de admin")
    mensajes = [r.getMessage() for r in caplog.records if r.name == "gestor.peticiones"]
    assert mensajes
    assert all("\n" not in m for m in mensajes)
    assert any(r"\n2026-01-01" in m for m in mensajes)


def test_limpiar_para_log_escapa_saltos_de_linea():
    from app.registro import limpiar_para_log

    assert limpiar_para_log("a\r\nb") == r"a\r\nb"
    assert limpiar_para_log(None) == "None"
