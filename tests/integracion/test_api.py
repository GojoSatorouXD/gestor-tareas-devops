"""Pruebas de integración de la API REST /api/tasks (petición HTTP -> BD -> respuesta)."""

from datetime import timedelta

from app.extensions import db
from app.models import Task


def test_health_ok(client):
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"status": "ok", "database": "ok"}


def test_health_503_si_la_bd_falla(client, monkeypatch):
    def fallar(*args, **kwargs):
        raise RuntimeError("BD caída")

    monkeypatch.setattr(db.session, "execute", fallar)
    respuesta = client.get("/health")
    assert respuesta.status_code == 503
    assert respuesta.get_json()["status"] == "error"


def test_listar_vacio(client):
    respuesta = client.get("/api/tasks")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == []


def test_crear_tarea(client):
    respuesta = client.post(
        "/api/tasks",
        json={
            "titulo": "Preparar sustentación",
            "prioridad": "alta",
            "fecha_limite": "2026-12-03",
            "categoria": "Universidad",
        },
    )
    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    assert datos["id"] > 0
    assert datos["titulo"] == "Preparar sustentación"
    assert datos["estado"] == "pendiente"
    assert datos["categoria"] == "universidad"
    assert db.session.get(Task, datos["id"]) is not None


def test_crear_con_datos_invalidos_devuelve_400(client):
    respuesta = client.post("/api/tasks", json={"titulo": "", "prioridad": "urgente"})
    assert respuesta.status_code == 400
    cuerpo = respuesta.get_json()
    assert cuerpo["error"] == "Datos inválidos"
    assert set(cuerpo["detalles"]) == {"titulo", "prioridad"}
    assert Task.query.count() == 0


def test_crear_sin_json_devuelve_400(client):
    respuesta = client.post("/api/tasks", data="no es json", content_type="text/plain")
    assert respuesta.status_code == 400


def test_obtener_tarea(client, crear_tarea):
    tarea = crear_tarea(titulo="Consultar")
    respuesta = client.get(f"/api/tasks/{tarea.id}")
    assert respuesta.status_code == 200
    assert respuesta.get_json()["titulo"] == "Consultar"


def test_obtener_inexistente_devuelve_404_json(client):
    respuesta = client.get("/api/tasks/999")
    assert respuesta.status_code == 404
    assert respuesta.get_json() == {"error": "Recurso no encontrado"}


def test_actualizar_con_put(client, crear_tarea):
    tarea = crear_tarea(titulo="Viejo")
    respuesta = client.put(
        f"/api/tasks/{tarea.id}", json={"titulo": "Nuevo", "estado": "en_progreso"}
    )
    assert respuesta.status_code == 200
    assert respuesta.get_json()["titulo"] == "Nuevo"
    assert respuesta.get_json()["estado"] == "en_progreso"


def test_actualizar_con_patch_parcial(client, crear_tarea):
    tarea = crear_tarea(titulo="Mantener", prioridad="baja")
    respuesta = client.patch(f"/api/tasks/{tarea.id}", json={"estado": "completada"})
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["titulo"] == "Mantener"
    assert datos["prioridad"] == "baja"
    assert datos["estado"] == "completada"


def test_actualizar_invalido_devuelve_400(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.patch(f"/api/tasks/{tarea.id}", json={"estado": "cancelada"})
    assert respuesta.status_code == 400


def test_actualizar_sin_json_devuelve_400(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.patch(f"/api/tasks/{tarea.id}", data="x", content_type="text/plain")
    assert respuesta.status_code == 400


def test_actualizar_inexistente_devuelve_404(client):
    assert client.patch("/api/tasks/999", json={"estado": "completada"}).status_code == 404


def test_eliminar_tarea(client, crear_tarea):
    tarea = crear_tarea()
    respuesta = client.delete(f"/api/tasks/{tarea.id}")
    assert respuesta.status_code == 204
    assert client.get(f"/api/tasks/{tarea.id}").status_code == 404


def test_eliminar_inexistente_devuelve_404(client):
    assert client.delete("/api/tasks/999").status_code == 404


def test_metodo_no_permitido_devuelve_405_json(client):
    respuesta = client.delete("/api/tasks")
    assert respuesta.status_code == 405
    assert respuesta.get_json() == {"error": "Método no permitido"}


def test_listar_con_filtros(client, tareas_variadas):
    respuesta = client.get("/api/tasks?prioridad=alta&q=banco")
    assert [t["titulo"] for t in respuesta.get_json()] == ["Llamar al banco"]


def test_listar_solo_vencidas(client, tareas_variadas):
    respuesta = client.get("/api/tasks?vencidas=true")
    datos = respuesta.get_json()
    assert [t["titulo"] for t in datos] == ["Informe mensual"]
    assert datos[0]["vencida"] is True


def test_estadisticas_api(client, tareas_variadas):
    respuesta = client.get("/api/tasks/estadisticas")
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["total"] == 4
    assert datos["vencidas"] == 1


def test_flujo_completo_crud(client, hoy):
    """Crea, consulta, completa y elimina una tarea como lo haría un cliente real."""
    ayer = (hoy - timedelta(days=1)).isoformat()
    creada = client.post("/api/tasks", json={"titulo": "Flujo", "fecha_limite": ayer}).get_json()
    assert creada["vencida"] is True

    completada = client.patch(
        f"/api/tasks/{creada['id']}", json={"estado": "completada"}
    ).get_json()
    assert completada["vencida"] is False

    assert client.delete(f"/api/tasks/{creada['id']}").status_code == 204
    assert client.get("/api/tasks").get_json() == []
