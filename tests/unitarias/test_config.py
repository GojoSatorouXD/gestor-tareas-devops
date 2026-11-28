"""Pruebas de la configuración y de los logs."""

import importlib
import logging

import app.config as config
from app.registro import FORMATO, configurar_logs


def test_config_lee_variables_de_entorno(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db:5432/x")
    monkeypatch.setenv("SECRET_KEY", "desde-entorno")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    modulo = importlib.reload(config)
    try:
        assert modulo.Config.SQLALCHEMY_DATABASE_URI == "postgresql://u:p@db:5432/x"
        assert modulo.Config.SECRET_KEY == "desde-entorno"
        assert modulo.Config.LOG_LEVEL == "DEBUG"
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_sin_secret_key_se_genera_una_aleatoria(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    modulo = importlib.reload(config)
    try:
        assert len(modulo.Config.SECRET_KEY) == 64
    finally:
        importlib.reload(config)


def test_formato_de_logs_incluye_fecha_nivel_y_mensaje():
    assert "%(asctime)s" in FORMATO
    assert "%(levelname)s" in FORMATO
    assert "%(message)s" in FORMATO


def test_configurar_logs_no_duplica_manejadores():
    configurar_logs("INFO")
    configurar_logs("INFO")
    propios = [h for h in logging.getLogger().handlers if getattr(h, "_gestor", False)]
    assert len(propios) == 1
