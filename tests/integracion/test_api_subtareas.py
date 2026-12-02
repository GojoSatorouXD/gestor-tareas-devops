"""Pruebas de la API de subtareas (checklist), historial y ordenamiento."""

import pytest

from app.models import Subtarea


@pytest.fixture
def tarea(client):
    return client.post("/api/tasks", json={"titulo": "Desplegar v1.0.0"}).get_json()


def _url(tarea, resto=""):
    return f"/api/tasks/{tarea['id']}/subtareas{resto}"


def test_checklist_vacio(client, tarea):
    datos = client.get(_url(tarea)).get_json()
    assert datos == {"progreso": {"total": 0, "hechas": 0, "porcentaje": 0}, "subtareas": []}


def test_crear_y_listar_subtareas(client, tarea):
    respuesta = client.post(_url(tarea), json={"texto": "Crear tag", "hecha": True})
    assert respuesta.status_code == 201
    assert respuesta.get_json()["texto"] == "Crear tag"
    client.post(_url(tarea), json={"texto": "Publicar release"})
    datos = client.get(_url(tarea)).get_json()
    assert datos["progreso"] == {"total": 2, "hechas": 1, "porcentaje": 50}
    assert [s["texto"] for s in datos["subtareas"]] == ["Crear tag", "Publicar release"]


@pytest.mark.parametrize("cuerpo", [{"texto": ""}, {}, {"texto": "x" * 201}])
def test_crear_subtarea_invalida(client, tarea, cuerpo):
    respuesta = client.post(_url(tarea), json=cuerpo)
    assert respuesta.status_code == 400
    assert "texto" in respuesta.get_json()["detalles"]


def test_cuerpo_no_json_en_subtareas(client, tarea):
    sid = client.post(_url(tarea), json={"texto": "a"}).get_json()["id"]
    assert client.post(_url(tarea), data="hola").status_code == 400
    assert client.patch(_url(tarea, f"/{sid}"), data="hola").status_code == 400


def test_actualizar_subtarea(client, tarea):
    sid = client.post(_url(tarea), json={"texto": "Paso"}).get_json()["id"]
    datos = client.patch(_url(tarea, f"/{sid}"), json={"hecha": True, "texto": "Paso 1"})
    assert datos.status_code == 200
    assert datos.get_json() == {
        "id": sid,
        "tarea_id": tarea["id"],
        "texto": "Paso 1",
        "hecha": True,
    }


def test_actualizar_subtarea_con_datos_invalidos(client, tarea):
    sid = client.post(_url(tarea), json={"texto": "Paso"}).get_json()["id"]
    assert client.patch(_url(tarea, f"/{sid}"), json={"hecha": "si"}).status_code == 400
    assert client.patch(_url(tarea, f"/{sid}"), json={"texto": " "}).status_code == 400


def test_eliminar_subtarea(client, tarea):
    sid = client.post(_url(tarea), json={"texto": "Paso"}).get_json()["id"]
    assert client.delete(_url(tarea, f"/{sid}")).status_code == 204
    assert Subtarea.query.count() == 0


def test_subtareas_de_tarea_inexistente_o_ajena(client, tarea):
    assert client.get("/api/tasks/999/subtareas").status_code == 404
    sid = client.post(_url(tarea), json={"texto": "Paso"}).get_json()["id"]
    otra = client.post("/api/tasks", json={"titulo": "Otra"}).get_json()
    assert client.patch(_url(otra, f"/{sid}"), json={"hecha": True}).status_code == 404
    assert client.delete(_url(otra, f"/{sid}")).status_code == 404


def test_historial_registra_todo_el_ciclo(client, tarea):
    sid = client.post(_url(tarea), json={"texto": "Paso"}).get_json()["id"]
    client.patch(_url(tarea, f"/{sid}"), json={"hecha": True})
    client.patch(_url(tarea, f"/{sid}"), json={"hecha": True})  # sin cambio: no registra
    client.patch(f"/api/tasks/{tarea['id']}", json={"estado": "completada"})
    client.patch(f"/api/tasks/{tarea['id']}", json={"estado": "completada"})  # sin cambio
    historial = client.get(f"/api/tasks/{tarea['id']}/historial").get_json()
    assert [h["accion"] for h in historial] == ["estado", "subtarea", "subtarea", "creada"]
    assert historial[0]["detalle"] == "estado: Pendiente → Completada"
    assert {"id", "fecha", "accion", "detalle"} == set(historial[0])


def test_historial_de_tarea_inexistente(client):
    assert client.get("/api/tasks/999/historial").status_code == 404


def test_listar_con_orden(client, tareas_variadas):
    titulos = [t["titulo"] for t in client.get("/api/tasks?orden=titulo&dir=desc").get_json()]
    assert titulos == sorted(titulos, key=str.lower, reverse=True)


@pytest.mark.regresion
def test_to_dict_de_la_tarea_no_incluye_subtareas(client, tarea):
    """Contrato: agregar el checklist no cambió la representación de una tarea."""
    client.post(_url(tarea), json={"texto": "Paso"})
    assert "subtareas" not in client.get(f"/api/tasks/{tarea['id']}").get_json()
