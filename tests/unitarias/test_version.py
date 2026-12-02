"""Pruebas del versionado semántico de la aplicación."""

import re
from pathlib import Path

from app.version import __version__

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def test_version_sigue_versionado_semantico():
    assert SEMVER.match(__version__)


def test_version_documentada_en_el_changelog():
    changelog = (Path(__file__).resolve().parents[2] / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in changelog


def test_version_en_config_metrica_y_paginas(app, client):
    assert app.config["VERSION"] == __version__
    metricas = client.get("/metrics").get_data(as_text=True)
    assert f'gestor_app_info{{version="{__version__}"}} 1.0' in metricas
    assert f"v{__version__}" in client.get("/").get_data(as_text=True)
    assert f"Versión <strong>{__version__}</strong>" in client.get("/acerca").get_data(as_text=True)
