"""Pruebas de los endpoints de demo y de la bandera DEMO_MODE."""

import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db


class ConfigDemo(TestingConfig):
    DEMO_MODE = True
    PROPAGATE_EXCEPTIONS = False


@pytest.fixture
def client_demo():
    aplicacion = create_app(ConfigDemo)
    with aplicacion.app_context():
        yield aplicacion.test_client()
        db.drop_all()
        db.engine.dispose()


def test_sin_demo_mode_los_endpoints_no_existen(client):
    assert client.get("/demo/error").status_code == 404
    assert client.get("/demo/lento").status_code == 404


def test_demo_error_responde_500_json_y_registra_log(client_demo, caplog):
    respuesta = client_demo.get("/demo/error")
    assert respuesta.status_code == 500
    assert respuesta.get_json() == {"error": "Error interno del servidor"}
    assert "Error simulado para la demo" in caplog.text


def test_demo_lento_espera_los_segundos_pedidos(client_demo, monkeypatch):
    esperas = []
    monkeypatch.setattr("app.rutas.demo.time.sleep", esperas.append)
    respuesta = client_demo.get("/demo/lento?segundos=2.5")
    assert respuesta.status_code == 200
    assert respuesta.get_json()["segundos"] == 2.5
    assert esperas == [2.5]


@pytest.mark.parametrize(("valor", "esperado"), [("99", 10.0), ("-5", 0.0), ("abc", 3.0)])
def test_demo_lento_limita_y_valida_el_tiempo(client_demo, monkeypatch, valor, esperado):
    monkeypatch.setattr("app.rutas.demo.time.sleep", lambda s: None)
    assert client_demo.get(f"/demo/lento?segundos={valor}").get_json()["segundos"] == esperado


def test_demo_mode_se_lee_del_entorno(monkeypatch):
    import importlib

    import app.config as config

    monkeypatch.setenv("DEMO_MODE", "true")
    try:
        assert importlib.reload(config).Config.DEMO_MODE is True
    finally:
        monkeypatch.undo()
        importlib.reload(config)
