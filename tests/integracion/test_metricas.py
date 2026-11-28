"""Pruebas de observabilidad: /metrics y logs de peticiones.

Las métricas de Prometheus son globales al proceso y se acumulan entre pruebas,
por eso se compara el valor ANTES y DESPUÉS de cada acción (delta).
"""

import logging
from datetime import timedelta

from prometheus_client import REGISTRY


def _valor(nombre, **etiquetas):
    return REGISTRY.get_sample_value(nombre, etiquetas) or 0.0


def test_metrics_responde_en_formato_prometheus(client):
    respuesta = client.get("/metrics")
    assert respuesta.status_code == 200
    assert respuesta.content_type.startswith("text/plain")
    texto = respuesta.get_data(as_text=True)
    assert "gestor_http_peticiones_total" in texto
    assert "gestor_tareas_vencidas" in texto


def test_cuenta_peticiones_por_ruta_plantilla(client, crear_tarea):
    tarea = crear_tarea()
    etiquetas = {"metodo": "GET", "ruta": "/api/tasks/<int:tarea_id>", "codigo": "200"}
    antes = _valor("gestor_http_peticiones_total", **etiquetas)
    client.get(f"/api/tasks/{tarea.id}")
    assert _valor("gestor_http_peticiones_total", **etiquetas) == antes + 1


def test_registra_latencia_en_histograma(client):
    etiquetas = {"metodo": "GET", "ruta": "/health"}
    antes = _valor("gestor_http_duracion_segundos_count", **etiquetas)
    client.get("/health")
    assert _valor("gestor_http_duracion_segundos_count", **etiquetas) == antes + 1


def test_cuenta_errores_4xx(client):
    etiquetas = {"metodo": "GET", "ruta": "/api/tasks/<int:tarea_id>", "codigo": "404"}
    antes = _valor("gestor_http_errores_total", **etiquetas)
    client.get("/api/tasks/999")
    assert _valor("gestor_http_errores_total", **etiquetas) == antes + 1


def test_ruta_inexistente_usa_etiqueta_fija(client):
    etiquetas = {"metodo": "GET", "ruta": "no_encontrada", "codigo": "404"}
    antes = _valor("gestor_http_errores_total", **etiquetas)
    client.get("/esto/no/existe/123")
    assert _valor("gestor_http_errores_total", **etiquetas) == antes + 1


def test_cuenta_errores_500(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/api/explota")
    def explota():
        raise RuntimeError("fallo simulado")

    etiquetas = {"metodo": "GET", "ruta": "/api/explota", "codigo": "500"}
    antes = _valor("gestor_http_errores_total", **etiquetas)
    assert client.get("/api/explota").status_code == 500
    assert _valor("gestor_http_errores_total", **etiquetas) == antes + 1


def test_metricas_de_negocio_crear_completar_eliminar(client):
    creadas = _valor("gestor_tareas_creadas_total")
    completadas = _valor("gestor_tareas_completadas_total")
    eliminadas = _valor("gestor_tareas_eliminadas_total")

    tarea = client.post("/api/tasks", json={"titulo": "Métricas"}).get_json()
    client.patch(f"/api/tasks/{tarea['id']}", json={"estado": "completada"})
    # Volver a "completar" una tarea ya completada no debe contar dos veces.
    client.patch(f"/api/tasks/{tarea['id']}", json={"estado": "completada"})
    client.delete(f"/api/tasks/{tarea['id']}")

    assert _valor("gestor_tareas_creadas_total") == creadas + 1
    assert _valor("gestor_tareas_completadas_total") == completadas + 1
    assert _valor("gestor_tareas_eliminadas_total") == eliminadas + 1


def test_metricas_de_negocio_desde_la_web(client, crear_tarea):
    creadas = _valor("gestor_tareas_creadas_total")
    completadas = _valor("gestor_tareas_completadas_total")
    client.post(
        "/tareas/nueva", data={"titulo": "Web", "prioridad": "media", "estado": "pendiente"}
    )
    tarea = crear_tarea()
    client.post(f"/tareas/{tarea.id}/completar")
    assert _valor("gestor_tareas_creadas_total") == creadas + 1
    assert _valor("gestor_tareas_completadas_total") == completadas + 1


def test_gauges_reflejan_la_base_de_datos(client, crear_tarea, hoy):
    crear_tarea(estado="pendiente", fecha_limite=hoy - timedelta(days=2))
    crear_tarea(estado="pendiente")
    crear_tarea(estado="completada")
    client.get("/metrics")
    assert _valor("gestor_tareas", estado="pendiente") == 2
    assert _valor("gestor_tareas", estado="completada") == 1
    assert _valor("gestor_tareas_vencidas") == 1


def test_log_de_cada_peticion(client, caplog):
    with caplog.at_level(logging.INFO, logger="gestor.peticiones"):
        client.get("/api/tasks?estado=pendiente")
        client.get("/api/tasks/999")
    mensajes = [(r.levelname, r.getMessage()) for r in caplog.records]
    assert any(
        nivel == "INFO" and "GET /api/tasks?estado=pendiente -> 200" in msg
        for nivel, msg in mensajes
    )
    assert any(nivel == "WARNING" and "GET /api/tasks/999 -> 404" in msg for nivel, msg in mensajes)
